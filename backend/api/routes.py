from flask import Blueprint, request, jsonify, current_app
from models import db, Project, Asset, LineageEdge
import gevent
from ai_engine.parser import LineageParser

api_bp = Blueprint('api', __name__)

def _get_or_create_asset(project_id, name):
    """Fetch existing asset or create a new one to avoid duplicates."""
    asset = Asset.query.filter_by(project_id=project_id, name=name).first()
    if not asset:
        # Infer a basic type from the name (can be enriched later)
        asset_type = 'pyspark_job' if '.' not in name else 'table'
        asset = Asset(project_id=project_id, name=name, asset_type=asset_type)
        db.session.add(asset)
        db.session.flush()  # Get the id without a full commit
    return asset

def _safe_emit(socketio, event, data):
    """Emit a SocketIO event, silently skip if server is not ready."""
    try:
        if socketio.server:
            socketio.emit(event, data)
    except Exception:
        pass

def background_parsing_task(project_id, script_content, app, socketio):
    """Runs LLM extraction in the background and persists results to DB."""
    with app.app_context():
        _safe_emit(socketio, 'job_status', {'status': 'started', 'project_id': project_id})
        print(f"[Job Manager] Starting parsing job for Project {project_id}...")

        parser = LineageParser()
        results = parser.process_script(script_content)

        if not results:
            _safe_emit(socketio, 'job_status', {'status': 'failed', 'project_id': project_id})
            return

        # Persist each chunk's lineage into Assets and LineageEdges
        for chunk_result in results:
            source_names = chunk_result.get('source_assets', [])
            target_names = chunk_result.get('target_assets', [])
            transformations = chunk_result.get('transformations', [])

            source_assets = [_get_or_create_asset(project_id, n) for n in source_names]
            target_assets = [_get_or_create_asset(project_id, n) for n in target_names]

            # Build explanation text from all transformations in this chunk
            explanation = '\n'.join(
                f"{t.get('target_column')}: {t.get('semantic_explanation')}"
                for t in transformations
            )

            # Create an edge from every source to every target
            for source in source_assets:
                for target in target_assets:
                    edge_exists = LineageEdge.query.filter_by(
                        project_id=project_id,
                        source_asset_id=source.id,
                        target_asset_id=target.id
                    ).first()
                    if not edge_exists:
                        edge = LineageEdge(
                            project_id=project_id,
                            source_asset_id=source.id,
                            target_asset_id=target.id,
                            semantic_explanation=explanation
                        )
                        db.session.add(edge)

        db.session.commit()
        print(f"[Job Manager] Parsing complete for Project {project_id}. {len(results)} chunks persisted.")
        _safe_emit(socketio, 'job_status', {'status': 'complete', 'project_id': project_id})


@api_bp.route('/projects', methods=['POST'])
def create_project():
    """Create a new isolated workspace for a data pipeline."""
    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({'error': 'Project name is required'}), 400

    if Project.query.filter_by(name=data['name']).first():
        return jsonify({'error': 'Project with this name already exists'}), 409

    new_project = Project(name=data['name'], description=data.get('description', ''))
    db.session.add(new_project)
    db.session.commit()

    return jsonify({'message': 'Project created', 'project_id': new_project.id}), 201


@api_bp.route('/projects/<int:project_id>/parse', methods=['POST'])
def trigger_parsing_job(project_id):
    """Accepts a SQL/PySpark script and triggers background AI extraction."""
    project = db.get_or_404(Project, project_id)
    script_content = request.json.get('script')

    if not script_content:
        return jsonify({'error': 'No script provided'}), 400

    from app import socketio
    app = current_app._get_current_object()
    gevent.spawn(background_parsing_task, project_id, script_content, app, socketio)

    return jsonify({
        'message': f'Parsing job initiated for project: {project.name}',
        'status': 'processing'
    }), 202

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize the SQLAlchemy instance
db = SQLAlchemy()

class Project(db.Model):
    """Isolated workspaces to handle distinct data pipelines securely."""
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Establish relationship to all assets within this project
    assets = db.relationship('Asset', backref='project', lazy=True, cascade="all, delete-orphan")

class Asset(db.Model):
    """Represents the Nodes in the lineage graph (e.g., Tables, Views, Files)."""
    __tablename__ = 'assets'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    asset_type = db.Column(db.String(50), nullable=False) # e.g., 'table', 'view', 'pyspark_job'
    schema_metadata = db.Column(db.Text, nullable=True) # Store as JSON string for interoperability

class LineageEdge(db.Model):
    """Represents the Transformations (Edges) connecting source and target assets."""
    __tablename__ = 'lineage_edges'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    
    # Relationships to track data flow
    source_asset_id = db.Column(db.Integer, db.ForeignKey('assets.id'), nullable=False)
    target_asset_id = db.Column(db.Integer, db.ForeignKey('assets.id'), nullable=False)
    
    # Storing the logic and the AI's interpretation
    transformation_code = db.Column(db.Text, nullable=True) # The raw SQL/PySpark logic
    semantic_explanation = db.Column(db.Text, nullable=True) # The LLM-generated English explanation
    is_verified = db.Column(db.Boolean, default=False)
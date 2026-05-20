from flask import Flask
from flask_socketio import SocketIO
from models import db
from dotenv import load_dotenv

load_dotenv()

# Module-level socketio so routes.py can import and emit events
socketio = SocketIO()

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///traceiq.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    socketio.init_app(app, async_mode='gevent')

    from api.routes import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()

    print("Trace.IQ Engine starting...")
    socketio.run(app, debug=True, port=5000, use_reloader=False)

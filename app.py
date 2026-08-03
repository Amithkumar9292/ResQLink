"""
ResQLink - Main Application Entry Point
==========================================
Multi Agency Disaster Coordination System
Built with Flask, SQLite, Leaflet.js, and Chart.js

Run: python app.py
Visit: http://localhost:5000
"""

import os
from flask import Flask, session
from config import config_map, Config
from database import init_db
from routes import register_blueprints


def create_app(config_name='development'):
    """
    Application factory pattern.
    Creates and configures the Flask application.
    """
    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config_map.get(config_name, config_map['default']))

    # Ensure required directories exist
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'static/uploads'), exist_ok=True)
    os.makedirs(os.path.join(app.config.get('UPLOAD_FOLDER', 'static/uploads'), 'photos'), exist_ok=True)
    os.makedirs(os.path.join(app.config.get('UPLOAD_FOLDER', 'static/uploads'), 'qrcodes'), exist_ok=True)
    os.makedirs(os.path.join(app.config.get('UPLOAD_FOLDER', 'static/uploads'), 'reports'), exist_ok=True)
    os.makedirs('database', exist_ok=True)
    os.makedirs(app.config.get('SESSION_FILE_DIR', 'flask_session'), exist_ok=True)

    # Initialize Flask-Session
    from flask_session import Session
    Session(app)

    # Initialize database
    init_db()

    # Register all Blueprints
    register_blueprints(app)

    # Context processor: inject common data into all templates
    @app.context_processor
    def inject_globals():
        """Make common data available to all templates."""
        from models import get_unread_count
        unread = 0
        user_role = session.get('role', '')
        user_name = session.get('full_name', '')
        user_id = session.get('user_id')
        if user_id:
            unread = get_unread_count(user_id)
        return {
            'app_name': Config.APP_NAME,
            'app_version': Config.APP_VERSION,
            'unread_notifications': unread,
            'current_role': user_role,
            'current_user_name': user_name,
            'current_user_id': user_id,
            'emergency_types': Config.EMERGENCY_TYPES,
            'user_roles': Config.USER_ROLES,
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return '''
        <div style="text-align:center;padding:100px;background:#0a0e27;color:#00d4ff;
                    min-height:100vh;font-family:Arial,sans-serif;">
            <h1 style="font-size:80px;margin-bottom:10px;">404</h1>
            <p style="font-size:24px;color:#8892b0;">Page Not Found</p>
            <a href="/" style="color:#ff6b35;font-size:18px;text-decoration:none;">
                ← Back to ResQLink
            </a>
        </div>
        ''', 404

    @app.errorhandler(500)
    def server_error(e):
        return '''
        <div style="text-align:center;padding:100px;background:#0a0e27;color:#ff4444;
                    min-height:100vh;font-family:Arial,sans-serif;">
            <h1 style="font-size:80px;margin-bottom:10px;">500</h1>
            <p style="font-size:24px;color:#8892b0;">Internal Server Error</p>
            <a href="/" style="color:#ff6b35;font-size:18px;text-decoration:none;">
                ← Back to ResQLink
            </a>
        </div>
        ''', 500

    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    print(f"""
    +==================================================+
    |          ResQLink v{Config.APP_VERSION}                        |
    |   Multi Agency Disaster Coordination System      |
    +==================================================+
    |   http://localhost:5000                          |
    |   Dashboard: /admin                              |
    |   Citizen Portal: /citizen                       |
    |   Response Center: /responder                    |
    +==================================================+
    |   Default Logins:                                |
    |   citizen1 / citizen123                          |
    |   police1  / police123                           |
    |   fire1    / fire123                             |
    |   hospital1/ hospital123                         |
    |   ndrf1    / ndrf123                             |
    |   district1/ district123                         |
    |   admin    / admin123                            |
    +==================================================+
    """)


    return app


# ── Application Entry Point ──────────────────────

if __name__ == '__main__':
    app = create_app('development')
    app.run(host='0.0.0.0', port=5000, debug=True)

"""
ResQLink - Routes Package
===========================
Flask Blueprint registration for modular routing.
"""

from flask import Blueprint


def register_blueprints(app):
    """Register all route blueprints with the Flask app."""
    from routes.auth import auth_bp
    from routes.citizen import citizen_bp
    from routes.responder import responder_bp
    from routes.admin import admin_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp, url_prefix='/citizen')
    app.register_blueprint(responder_bp, url_prefix='/responder')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')

"""
ResQLink - Configuration Module
================================
Centralized configuration for the Flask application.
Supports Development and Production environments.
"""

import os

# Base directory of the application
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'resqlink-secret-key-2024-disaster-coordination')
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'resqlink.db')
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    SESSION_TYPE = 'filesystem'
    SESSION_FILE_DIR = os.path.join(BASE_DIR, 'flask_session')
    SESSION_PERMANENT = False
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # Application settings
    APP_NAME = 'ResQLink'
    APP_VERSION = '1.0.0'
    APP_DESCRIPTION = 'Multi Agency Disaster Coordination System'

    # Pagination
    ITEMS_PER_PAGE = 10

    # Simulated weather update interval (seconds)
    WEATHER_UPDATE_INTERVAL = 300

    # Emergency types supported
    EMERGENCY_TYPES = [
        'Fire', 'Flood', 'Earthquake', 'Road Accident',
        'Medical Emergency', 'Building Collapse', 'Landslide', 'Cyclone'
    ]

    # Agency types
    AGENCY_TYPES = ['Police', 'Fire Department', 'Hospital', 'NDRF']

    # User roles
    USER_ROLES = [
        'citizen', 'police', 'fire', 'hospital',
        'ndrf', 'district_admin', 'administrator'
    ]

    # Priority levels
    PRIORITY_LEVELS = ['Critical', 'High', 'Medium', 'Low']

    # Resource types
    RESOURCE_TYPES = [
        'Ambulance', 'Fire Truck', 'Police Vehicle',
        'Rescue Team', 'Medical Kit'
    ]


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing environment configuration."""
    DEBUG = True
    TESTING = True
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'test_resqlink.db')


# Configuration mapping
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

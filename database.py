"""
ResQLink - Database Module
===========================
Handles SQLite database initialization, connection management,
table creation, and seeding of default data.
"""

import sqlite3
import os
import hashlib
from datetime import datetime, timedelta
import random

from config import Config


def get_db_connection():
    """
    Create and return a new database connection.
    Uses Row factory for dict-like access to columns.
    """
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def hash_password(password):
    """Hash a password using SHA-256 with a static salt."""
    salt = "resqlink_salt_2024"
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def init_db():
    """Initialize the database: create all tables and seed default data."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # ──────────────────────────────────────────────
    # TABLE: users
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN (
                'citizen','police','fire','hospital',
                'ndrf','district_admin','administrator'
            )),
            full_name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            agency_id INTEGER,
            avatar TEXT DEFAULT 'default.png',
            is_active INTEGER DEFAULT 1,
            last_login TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (agency_id) REFERENCES agencies(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: agencies
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN (
                'Police','Fire Department','Hospital','NDRF'
            )),
            address TEXT,
            latitude REAL,
            longitude REAL,
            phone TEXT,
            email TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now'))
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: incidents
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            citizen_id INTEGER NOT NULL,
            emergency_type TEXT NOT NULL,
            description TEXT,
            latitude REAL,
            longitude REAL,
            address TEXT,
            photo TEXT,
            num_victims INTEGER DEFAULT 1,
            severity INTEGER DEFAULT 5,
            priority_score REAL DEFAULT 0,
            priority_level TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending' CHECK(status IN (
                'Pending','Assigned','Accepted','On The Way',
                'Reached','Rescue Completed','Cancelled'
            )),
            assigned_agency_id INTEGER,
            weather_condition TEXT,
            is_offline INTEGER DEFAULT 0,
            qr_code TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            resolved_at TEXT,
            FOREIGN KEY (citizen_id) REFERENCES users(id),
            FOREIGN KEY (assigned_agency_id) REFERENCES agencies(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: resources
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_id INTEGER NOT NULL,
            resource_type TEXT NOT NULL,
            name TEXT NOT NULL,
            total INTEGER DEFAULT 0,
            available INTEGER DEFAULT 0,
            in_use INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Available',
            last_updated TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (agency_id) REFERENCES agencies(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: assignments
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER NOT NULL,
            responder_id INTEGER,
            agency_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Assigned' CHECK(status IN (
                'Assigned','Accepted','On The Way',
                'Reached','Rescue Completed','Cancelled'
            )),
            notes TEXT,
            accepted_at TEXT,
            enroute_at TEXT,
            arrived_at TEXT,
            completed_at TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (incident_id) REFERENCES incidents(id),
            FOREIGN KEY (responder_id) REFERENCES users(id),
            FOREIGN KEY (agency_id) REFERENCES agencies(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: notifications
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'info' CHECK(type IN (
                'info','warning','danger','success','email','sms'
            )),
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: activity_logs
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            ip_address TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: emergency_history
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emergency_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            note TEXT,
            updated_by INTEGER,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (incident_id) REFERENCES incidents(id),
            FOREIGN KEY (updated_by) REFERENCES users(id)
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: relief_centers
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS relief_centers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            address TEXT,
            latitude REAL,
            longitude REAL,
            capacity INTEGER DEFAULT 100,
            current_occupancy INTEGER DEFAULT 0,
            phone TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now'))
        )
    ''')

    # ──────────────────────────────────────────────
    # TABLE: helpline_numbers
    # ──────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS helpline_numbers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            number TEXT NOT NULL,
            category TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    ''')

    conn.commit()

    # Seed default data if tables are empty
    _seed_data(conn)

    conn.close()
    print("[ResQLink] Database initialized successfully.")


def _seed_data(conn):
    """Populate the database with default seed data."""
    cursor = conn.cursor()

    # Check if users already exist
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] > 0:
        return  # Already seeded

    # ── Seed Agencies ──────────────────────────────
    agencies = [
        ('Central Police Station', 'Police', 'MG Road, Delhi', 28.6139, 77.2090, '100', 'police@resqlink.in'),
        ('South Police Station', 'Police', 'South Delhi', 28.5500, 77.2200, '100', 'south.police@resqlink.in'),
        ('City Fire Station', 'Fire Department', 'Connaught Place, Delhi', 28.6315, 77.2167, '101', 'fire@resqlink.in'),
        ('East Fire Station', 'Fire Department', 'East Delhi', 28.6280, 77.2950, '101', 'east.fire@resqlink.in'),
        ('AIIMS Hospital', 'Hospital', 'Ansari Nagar, Delhi', 28.5672, 77.2100, '102', 'aiims@resqlink.in'),
        ('Safdarjung Hospital', 'Hospital', 'Ring Road, Delhi', 28.5685, 77.2066, '108', 'safdarjung@resqlink.in'),
        ('NDRF Battalion 1', 'NDRF', 'Aundh Camp, Delhi', 28.6350, 77.2250, '1078', 'ndrf1@resqlink.in'),
        ('NDRF Battalion 2', 'NDRF', 'Dwarka, Delhi', 28.5921, 77.0460, '1078', 'ndrf2@resqlink.in'),
    ]
    for a in agencies:
        cursor.execute('''
            INSERT INTO agencies (name, type, address, latitude, longitude, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', a)

    # ── Seed Default Users ─────────────────────────
    default_users = [
        ('citizen1', hash_password('citizen123'), 'citizen', 'Rahul Sharma', '9876543210', 'rahul@resqlink.in', None),
        ('citizen2', hash_password('citizen123'), 'citizen', 'Priya Singh', '9876543211', 'priya@resqlink.in', None),
        ('police1', hash_password('police123'), 'police', 'Inspector Vikram', '9876543212', 'vikram@resqlink.in', 1),
        ('police2', hash_password('police123'), 'police', 'SI Meera Kaur', '9876543213', 'meera@resqlink.in', 2),
        ('fire1', hash_password('fire123'), 'fire', 'Fire Chief Arjun', '9876543214', 'arjun@resqlink.in', 3),
        ('fire2', hash_password('fire123'), 'fire', 'Firefighter Deepak', '9876543215', 'deepak@resqlink.in', 4),
        ('hospital1', hash_password('hospital123'), 'hospital', 'Dr. Ananya Gupta', '9876543216', 'ananya@resqlink.in', 5),
        ('hospital2', hash_password('hospital123'), 'hospital', 'Dr. Rajesh Kumar', '9876543217', 'rajesh@resqlink.in', 6),
        ('ndrf1', hash_password('ndrf123'), 'ndrf', 'Cmdr. Suresh Patil', '9876543218', 'suresh@resqlink.in', 7),
        ('ndrf2', hash_password('ndrf123'), 'ndrf', 'Lt. Kavita Nair', '9876543219', 'kavita@resqlink.in', 8),
        ('district1', hash_password('district123'), 'district_admin', 'DC Anil Verma', '9876543220', 'anil@resqlink.in', None),
        ('admin', hash_password('admin123'), 'administrator', 'System Admin', '9876543221', 'admin@resqlink.in', None),
    ]
    for u in default_users:
        cursor.execute('''
            INSERT INTO users (username, password_hash, role, full_name, phone, email, agency_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', u)

    # ── Seed Resources ─────────────────────────────
    resource_data = [
        # Police resources
        (1, 'Police Vehicle', 'Patrol Car Alpha', 10, 8, 2),
        (1, 'Police Vehicle', 'Patrol Car Bravo', 8, 6, 2),
        (2, 'Police Vehicle', 'Patrol Car Charlie', 6, 5, 1),
        # Fire resources
        (3, 'Fire Truck', 'Engine 1', 5, 4, 1),
        (3, 'Fire Truck', 'Ladder Truck 1', 3, 2, 1),
        (4, 'Fire Truck', 'Engine 2', 4, 3, 1),
        # Hospital resources
        (5, 'Ambulance', 'AMB-001', 10, 7, 3),
        (5, 'Medical Kit', 'Trauma Kit A', 50, 40, 10),
        (6, 'Ambulance', 'AMB-002', 8, 6, 2),
        (6, 'Medical Kit', 'Trauma Kit B', 40, 35, 5),
        # NDRF resources
        (7, 'Rescue Team', 'Alpha Squad', 5, 4, 1),
        (7, 'Medical Kit', 'Field Kit 1', 30, 25, 5),
        (8, 'Rescue Team', 'Bravo Squad', 4, 3, 1),
        (8, 'Ambulance', 'NDRF-AMB-001', 3, 2, 1),
    ]
    for r in resource_data:
        cursor.execute('''
            INSERT INTO resources (agency_id, resource_type, name, total, available, in_use)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', r)

    # ── Seed Relief Centers ────────────────────────
    relief_centers = [
        ('Red Cross Relief Camp', 'Relief Camp', 'Rajpath, Delhi', 28.6129, 77.2295, 500, 120, '011-23456789'),
        ('Community Shelter Alpha', 'Shelter', 'Dwarka Sec 10', 28.5850, 77.0500, 300, 45, '011-23456790'),
        ('Emergency Safe Zone', 'Safe Zone', 'India Gate Area', 28.6129, 77.2295, 1000, 0, '011-23456791'),
        ('District Hospital Camp', 'Relief Camp', 'GTB Nagar', 28.6990, 77.2050, 400, 89, '011-23456792'),
        ('School Shelter Beta', 'Shelter', 'Nehru Place', 28.5494, 77.2529, 200, 33, '011-23456793'),
    ]
    for rc in relief_centers:
        cursor.execute('''
            INSERT INTO relief_centers (name, type, address, latitude, longitude, capacity, current_occupancy, phone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', rc)

    # ── Seed Helpline Numbers ──────────────────────
    helplines = [
        ('National Emergency', '112', 'Emergency'),
        ('Police', '100', 'Emergency'),
        ('Fire Brigade', '101', 'Emergency'),
        ('Ambulance', '102', 'Emergency'),
        ('Disaster Management (NDRF)', '1078', 'Disaster'),
        ('Women Helpline', '1091', 'Safety'),
        ('Child Helpline', '1098', 'Safety'),
        ('Senior Citizen Helpline', '14567', 'Safety'),
        ('Blood Bank', '104', 'Medical'),
        ('Mental Health Helpline', '08046110007', 'Medical'),
        ('Earthquake / Flood Relief', '1070', 'Disaster'),
        ('Road Accident Emergency', '1073', 'Emergency'),
    ]
    for h in helplines:
        cursor.execute('''
            INSERT INTO helpline_numbers (name, number, category)
            VALUES (?, ?, ?)
        ''', h)

    # ── Seed Sample Incidents ──────────────────────
    now = datetime.utcnow()
    sample_incidents = [
        (1, 'Fire', 'Major fire in residential building, 3rd floor', 28.6139, 77.2090,
         'MG Road, Delhi', None, 5, 8, 82.5, 'Critical', 'Rescue Completed', 3,
         'Clear', 0, (now - timedelta(hours=48)).strftime('%Y-%m-%d %H:%M:%S'),
         (now - timedelta(hours=44)).strftime('%Y-%m-%d %H:%M:%S')),
        (2, 'Flood', 'Water logging in basement, people trapped', 28.5500, 77.2200,
         'South Delhi', None, 3, 7, 71.0, 'High', 'On The Way', 7,
         'Rainy', 0, (now - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S'), None),
        (1, 'Medical Emergency', 'Heart attack victim needs immediate help', 28.5672, 77.2100,
         'Ansari Nagar, Delhi', None, 1, 9, 78.5, 'High', 'Reached', 5,
         'Clear', 0, (now - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S'), None),
        (2, 'Road Accident', 'Multi-vehicle collision on highway', 28.6280, 77.2950,
         'NH24, East Delhi', None, 8, 8, 88.0, 'Critical', 'Pending', None,
         'Foggy', 0, (now - timedelta(minutes=30)).strftime('%Y-%m-%d %H:%M:%S'), None),
        (1, 'Earthquake', 'Building partially collapsed after tremor', 28.6350, 77.2250,
         'Central Delhi', None, 15, 9, 95.0, 'Critical', 'Assigned', 7,
         'Clear', 0, (now - timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S'), None),
    ]
    for inc in sample_incidents:
        cursor.execute('''
            INSERT INTO incidents (citizen_id, emergency_type, description, latitude, longitude,
                address, photo, num_victims, severity, priority_score, priority_level,
                status, assigned_agency_id, weather_condition, is_offline, created_at, resolved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', inc)

    # ── Seed Emergency History for sample incidents ──
    history_entries = [
        (1, 'Pending', 'SOS submitted by citizen', 1, (now - timedelta(hours=48)).strftime('%Y-%m-%d %H:%M:%S')),
        (1, 'Assigned', 'Assigned to City Fire Station', 12, (now - timedelta(hours=47, minutes=50)).strftime('%Y-%m-%d %H:%M:%S')),
        (1, 'Accepted', 'Mission accepted by Fire Chief Arjun', 5, (now - timedelta(hours=47, minutes=45)).strftime('%Y-%m-%d %H:%M:%S')),
        (1, 'On The Way', 'Fire truck dispatched', 5, (now - timedelta(hours=47, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')),
        (1, 'Reached', 'Team arrived at location', 5, (now - timedelta(hours=47)).strftime('%Y-%m-%d %H:%M:%S')),
        (1, 'Rescue Completed', 'All victims rescued, fire extinguished', 5, (now - timedelta(hours=44)).strftime('%Y-%m-%d %H:%M:%S')),
        (2, 'Pending', 'SOS submitted by citizen', 2, (now - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S')),
        (2, 'Assigned', 'Assigned to NDRF Battalion 1', 12, (now - timedelta(hours=5, minutes=50)).strftime('%Y-%m-%d %H:%M:%S')),
        (2, 'On The Way', 'Rescue team dispatched', 9, (now - timedelta(hours=5, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')),
        (3, 'Pending', 'SOS submitted', 1, (now - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S')),
        (3, 'Assigned', 'Assigned to AIIMS Hospital', 12, (now - timedelta(hours=1, minutes=55)).strftime('%Y-%m-%d %H:%M:%S')),
        (3, 'Accepted', 'Ambulance dispatched', 7, (now - timedelta(hours=1, minutes=50)).strftime('%Y-%m-%d %H:%M:%S')),
        (3, 'Reached', 'Doctor at scene', 7, (now - timedelta(hours=1, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')),
        (4, 'Pending', 'SOS submitted - multi-vehicle collision', 2, (now - timedelta(minutes=30)).strftime('%Y-%m-%d %H:%M:%S')),
        (5, 'Pending', 'SOS submitted - earthquake damage', 1, (now - timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')),
        (5, 'Assigned', 'Assigned to NDRF Battalion 1', 12, (now - timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S')),
    ]
    for h in history_entries:
        cursor.execute('''
            INSERT INTO emergency_history (incident_id, status, note, updated_by, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', h)

    # ── Seed Notifications ─────────────────────────
    notif_data = [
        (1, 'SOS Received', 'Your emergency request #1 has been received. Help is on the way.', 'success'),
        (1, 'Rescue Completed', 'Emergency #1 has been resolved. Stay safe!', 'success'),
        (5, 'New Assignment', 'New fire emergency assigned to your station. Incident #1.', 'warning'),
        (7, 'New Assignment', 'Flood rescue assigned to NDRF. Incident #2.', 'warning'),
        (12, 'System Alert', 'Critical earthquake incident reported. All agencies alerted.', 'danger'),
    ]
    for n in notif_data:
        cursor.execute('''
            INSERT INTO notifications (user_id, title, message, type)
            VALUES (?, ?, ?, ?)
        ''', n)

    # ── Seed Activity Logs ─────────────────────────
    log_data = [
        (12, 'System Initialized', 'ResQLink system started', '127.0.0.1'),
        (1, 'SOS Submitted', 'Fire emergency reported at MG Road', '192.168.1.10'),
        (5, 'Mission Accepted', 'Fire Chief accepted incident #1', '192.168.1.20'),
        (2, 'SOS Submitted', 'Flood emergency reported at South Delhi', '192.168.1.11'),
    ]
    for l in log_data:
        cursor.execute('''
            INSERT INTO activity_logs (user_id, action, details, ip_address)
            VALUES (?, ?, ?, ?)
        ''', l)

    conn.commit()
    print("[ResQLink] Default data seeded successfully.")


if __name__ == '__main__':
    init_db()

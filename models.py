"""
ResQLink - Models Module
=========================
Data helper functions for interacting with database tables.
Provides CRUD operations for Users, Incidents, Resources,
Assignments, Notifications, ActivityLogs, and EmergencyHistory.
"""

from database import get_db_connection, hash_password
from datetime import datetime


# ═══════════════════════════════════════════════
#  USER OPERATIONS
# ═══════════════════════════════════════════════

def get_user_by_username(username):
    """Fetch a single user by username."""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    """Fetch a single user by ID."""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user


def create_user(username, password, role, full_name, phone='', email='', agency_id=None):
    """Create a new user and return the user ID."""
    conn = get_db_connection()
    cursor = conn.execute('''
        INSERT INTO users (username, password_hash, role, full_name, phone, email, agency_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (username, hash_password(password), role, full_name, phone, email, agency_id))
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return user_id


def get_all_users(role=None, page=1, per_page=10, search=''):
    """Fetch all users with optional filtering, search, and pagination."""
    conn = get_db_connection()
    query = 'SELECT * FROM users WHERE 1=1'
    params = []

    if role:
        query += ' AND role = ?'
        params.append(role)

    if search:
        query += ' AND (full_name LIKE ? OR username LIKE ? OR email LIKE ?)'
        params.extend([f'%{search}%'] * 3)

    # Get total count
    count_query = query.replace('SELECT *', 'SELECT COUNT(*)')
    total = conn.execute(count_query, params).fetchone()[0]

    # Add pagination
    query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
    params.extend([per_page, (page - 1) * per_page])

    users = conn.execute(query, params).fetchall()
    conn.close()
    return users, total


def update_user(user_id, **kwargs):
    """Update user fields dynamically."""
    conn = get_db_connection()
    allowed_fields = ['full_name', 'phone', 'email', 'role', 'agency_id', 'is_active', 'last_login']
    set_clauses = []
    params = []
    for key, value in kwargs.items():
        if key in allowed_fields:
            set_clauses.append(f'{key} = ?')
            params.append(value)
    if set_clauses:
        params.append(user_id)
        conn.execute(f"UPDATE users SET {', '.join(set_clauses)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def delete_user(user_id):
    """Soft-delete (deactivate) a user."""
    conn = get_db_connection()
    conn.execute('UPDATE users SET is_active = 0 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()


# ═══════════════════════════════════════════════
#  INCIDENT OPERATIONS
# ═══════════════════════════════════════════════

def create_incident(citizen_id, emergency_type, description, latitude, longitude,
                    address='', photo=None, num_victims=1, severity=5,
                    priority_score=0, priority_level='Medium', weather='Clear', is_offline=0):
    """Create a new incident and return the incident ID."""
    conn = get_db_connection()
    cursor = conn.execute('''
        INSERT INTO incidents (citizen_id, emergency_type, description, latitude, longitude,
            address, photo, num_victims, severity, priority_score, priority_level,
            weather_condition, is_offline)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (citizen_id, emergency_type, description, latitude, longitude,
          address, photo, num_victims, severity, priority_score, priority_level,
          weather, is_offline))
    conn.commit()
    incident_id = cursor.lastrowid
    conn.close()
    return incident_id


def get_incident_by_id(incident_id):
    """Fetch a single incident by ID with citizen info."""
    conn = get_db_connection()
    incident = conn.execute('''
        SELECT i.*, u.full_name as citizen_name, u.phone as citizen_phone,
               a.name as agency_name, a.type as agency_type
        FROM incidents i
        LEFT JOIN users u ON i.citizen_id = u.id
        LEFT JOIN agencies a ON i.assigned_agency_id = a.id
        WHERE i.id = ?
    ''', (incident_id,)).fetchone()
    conn.close()
    return incident


def get_all_incidents(status=None, priority=None, emergency_type=None,
                      page=1, per_page=10, search='', sort_by='created_at',
                      sort_order='DESC', agency_id=None, citizen_id=None):
    """Fetch incidents with comprehensive filtering, search, sorting, and pagination."""
    conn = get_db_connection()
    query = '''
        SELECT i.*, u.full_name as citizen_name, u.phone as citizen_phone,
               a.name as agency_name
        FROM incidents i
        LEFT JOIN users u ON i.citizen_id = u.id
        LEFT JOIN agencies a ON i.assigned_agency_id = a.id
        WHERE 1=1
    '''
    params = []

    if status:
        query += ' AND i.status = ?'
        params.append(status)

    if priority:
        query += ' AND i.priority_level = ?'
        params.append(priority)

    if emergency_type:
        query += ' AND i.emergency_type = ?'
        params.append(emergency_type)

    if agency_id:
        query += ' AND i.assigned_agency_id = ?'
        params.append(agency_id)

    if citizen_id:
        query += ' AND i.citizen_id = ?'
        params.append(citizen_id)

    if search:
        query += ' AND (i.description LIKE ? OR i.address LIKE ? OR u.full_name LIKE ?)'
        params.extend([f'%{search}%'] * 3)

    # Count query
    count_query = query.replace(
        'SELECT i.*, u.full_name as citizen_name, u.phone as citizen_phone,\n               a.name as agency_name',
        'SELECT COUNT(*)'
    )
    total = conn.execute(count_query, params).fetchone()[0]

    # Sort and paginate
    allowed_sort = ['created_at', 'priority_score', 'status', 'emergency_type']
    if sort_by not in allowed_sort:
        sort_by = 'created_at'
    sort_order = 'DESC' if sort_order.upper() == 'DESC' else 'ASC'

    query += f' ORDER BY i.{sort_by} {sort_order} LIMIT ? OFFSET ?'
    params.extend([per_page, (page - 1) * per_page])

    incidents = conn.execute(query, params).fetchall()
    conn.close()
    return incidents, total


def update_incident(incident_id, **kwargs):
    """Update incident fields dynamically."""
    conn = get_db_connection()
    allowed_fields = [
        'status', 'assigned_agency_id', 'priority_score', 'priority_level',
        'description', 'num_victims', 'severity', 'resolved_at', 'updated_at', 'qr_code'
    ]
    set_clauses = []
    params = []
    for key, value in kwargs.items():
        if key in allowed_fields:
            set_clauses.append(f'{key} = ?')
            params.append(value)
    if set_clauses:
        set_clauses.append("updated_at = datetime('now')")
        params.append(incident_id)
        conn.execute(f"UPDATE incidents SET {', '.join(set_clauses)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def get_incident_statistics():
    """Get aggregate statistics for the dashboard."""
    conn = get_db_connection()
    stats = {}

    stats['total'] = conn.execute('SELECT COUNT(*) FROM incidents').fetchone()[0]
    stats['pending'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status = 'Pending'").fetchone()[0]
    stats['assigned'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status IN ('Assigned','Accepted','On The Way','Reached')").fetchone()[0]
    stats['resolved'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status = 'Rescue Completed'").fetchone()[0]
    stats['critical'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE priority_level = 'Critical'").fetchone()[0]
    stats['high'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE priority_level = 'High'").fetchone()[0]
    stats['medium'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE priority_level = 'Medium'").fetchone()[0]
    stats['low'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE priority_level = 'Low'").fetchone()[0]

    # Average response time (in minutes) for completed incidents
    avg_resp = conn.execute('''
        SELECT AVG(
            (julianday(resolved_at) - julianday(created_at)) * 24 * 60
        ) FROM incidents WHERE status = 'Rescue Completed' AND resolved_at IS NOT NULL
    ''').fetchone()[0]
    stats['avg_response_time'] = round(avg_resp, 1) if avg_resp else 0

    # By type
    type_stats = conn.execute('''
        SELECT emergency_type, COUNT(*) as count FROM incidents
        GROUP BY emergency_type ORDER BY count DESC
    ''').fetchall()
    stats['by_type'] = [dict(row) for row in type_stats]

    # By day (last 7 days)
    daily_stats = conn.execute('''
        SELECT date(created_at) as day, COUNT(*) as count
        FROM incidents
        WHERE created_at >= datetime('now', '-7 days')
        GROUP BY date(created_at)
        ORDER BY day
    ''').fetchall()
    stats['daily'] = [dict(row) for row in daily_stats]

    conn.close()
    return stats


# ═══════════════════════════════════════════════
#  AGENCY OPERATIONS
# ═══════════════════════════════════════════════

def get_all_agencies():
    """Fetch all active agencies."""
    conn = get_db_connection()
    agencies = conn.execute('SELECT * FROM agencies WHERE is_active = 1').fetchall()
    conn.close()
    return agencies


def get_agency_by_id(agency_id):
    """Fetch a single agency by ID."""
    conn = get_db_connection()
    agency = conn.execute('SELECT * FROM agencies WHERE id = ?', (agency_id,)).fetchone()
    conn.close()
    return agency


def create_agency(name, agency_type, address, latitude, longitude, phone, email):
    """Create a new agency."""
    conn = get_db_connection()
    cursor = conn.execute('''
        INSERT INTO agencies (name, type, address, latitude, longitude, phone, email)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, agency_type, address, latitude, longitude, phone, email))
    conn.commit()
    agency_id = cursor.lastrowid
    conn.close()
    return agency_id


def update_agency(agency_id, **kwargs):
    """Update agency fields."""
    conn = get_db_connection()
    allowed = ['name', 'type', 'address', 'latitude', 'longitude', 'phone', 'email', 'is_active']
    sets = []
    params = []
    for k, v in kwargs.items():
        if k in allowed:
            sets.append(f'{k} = ?')
            params.append(v)
    if sets:
        params.append(agency_id)
        conn.execute(f"UPDATE agencies SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def get_agency_performance():
    """Get performance metrics for all agencies."""
    conn = get_db_connection()
    performance = conn.execute('''
        SELECT a.id, a.name, a.type,
            COUNT(i.id) as total_incidents,
            SUM(CASE WHEN i.status = 'Rescue Completed' THEN 1 ELSE 0 END) as resolved,
            SUM(CASE WHEN i.status IN ('Pending','Assigned','Accepted','On The Way','Reached') THEN 1 ELSE 0 END) as active,
            AVG(CASE WHEN i.resolved_at IS NOT NULL
                THEN (julianday(i.resolved_at) - julianday(i.created_at)) * 24 * 60
                ELSE NULL END) as avg_response_min
        FROM agencies a
        LEFT JOIN incidents i ON a.id = i.assigned_agency_id
        WHERE a.is_active = 1
        GROUP BY a.id
        ORDER BY total_incidents DESC
    ''').fetchall()
    conn.close()
    return [dict(row) for row in performance]


# ═══════════════════════════════════════════════
#  RESOURCE OPERATIONS
# ═══════════════════════════════════════════════

def get_resources_by_agency(agency_id):
    """Fetch all resources for a given agency."""
    conn = get_db_connection()
    resources = conn.execute('''
        SELECT r.*, a.name as agency_name
        FROM resources r
        JOIN agencies a ON r.agency_id = a.id
        WHERE r.agency_id = ?
    ''', (agency_id,)).fetchall()
    conn.close()
    return resources


def get_all_resources():
    """Fetch all resources across all agencies."""
    conn = get_db_connection()
    resources = conn.execute('''
        SELECT r.*, a.name as agency_name, a.type as agency_type
        FROM resources r
        JOIN agencies a ON r.agency_id = a.id
        ORDER BY a.name, r.resource_type
    ''').fetchall()
    conn.close()
    return resources


def update_resource(resource_id, available=None, in_use=None, total=None):
    """Update resource counts."""
    conn = get_db_connection()
    sets = []
    params = []
    if available is not None:
        sets.append('available = ?')
        params.append(available)
    if in_use is not None:
        sets.append('in_use = ?')
        params.append(in_use)
    if total is not None:
        sets.append('total = ?')
        params.append(total)
    if sets:
        sets.append("last_updated = datetime('now')")
        params.append(resource_id)
        conn.execute(f"UPDATE resources SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def get_resource_summary():
    """Get aggregate resource summary for dashboard."""
    conn = get_db_connection()
    summary = conn.execute('''
        SELECT resource_type,
            SUM(total) as total,
            SUM(available) as available,
            SUM(in_use) as in_use
        FROM resources
        GROUP BY resource_type
    ''').fetchall()
    conn.close()
    return [dict(row) for row in summary]


# ═══════════════════════════════════════════════
#  ASSIGNMENT OPERATIONS
# ═══════════════════════════════════════════════

def create_assignment(incident_id, agency_id, responder_id=None):
    """Create a new assignment."""
    conn = get_db_connection()
    cursor = conn.execute('''
        INSERT INTO assignments (incident_id, agency_id, responder_id)
        VALUES (?, ?, ?)
    ''', (incident_id, agency_id, responder_id))
    conn.commit()
    assignment_id = cursor.lastrowid
    conn.close()
    return assignment_id


def update_assignment_status(assignment_id, status, notes=''):
    """Update assignment status with timestamp tracking."""
    conn = get_db_connection()
    now = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    time_field_map = {
        'Accepted': 'accepted_at',
        'On The Way': 'enroute_at',
        'Reached': 'arrived_at',
        'Rescue Completed': 'completed_at'
    }
    time_field = time_field_map.get(status)
    if time_field:
        conn.execute(
            f"UPDATE assignments SET status = ?, notes = ?, {time_field} = ? WHERE id = ?",
            (status, notes, now, assignment_id)
        )
    else:
        conn.execute(
            "UPDATE assignments SET status = ?, notes = ? WHERE id = ?",
            (status, notes, assignment_id)
        )
    conn.commit()
    conn.close()


def get_assignments_for_incident(incident_id):
    """Get all assignments for an incident."""
    conn = get_db_connection()
    assignments = conn.execute('''
        SELECT as2.*, u.full_name as responder_name, ag.name as agency_name
        FROM assignments as2
        LEFT JOIN users u ON as2.responder_id = u.id
        LEFT JOIN agencies ag ON as2.agency_id = ag.id
        WHERE as2.incident_id = ?
        ORDER BY as2.created_at DESC
    ''', (incident_id,)).fetchall()
    conn.close()
    return assignments


def get_assignments_for_responder(responder_id):
    """Get all assignments for a responder."""
    conn = get_db_connection()
    assignments = conn.execute('''
        SELECT as2.*, i.emergency_type, i.description, i.latitude, i.longitude,
               i.priority_level, i.status as incident_status,
               u.full_name as citizen_name, u.phone as citizen_phone
        FROM assignments as2
        JOIN incidents i ON as2.incident_id = i.id
        LEFT JOIN users u ON i.citizen_id = u.id
        WHERE as2.responder_id = ? OR (as2.responder_id IS NULL AND as2.agency_id = (
            SELECT agency_id FROM users WHERE id = ?
        ))
        ORDER BY as2.created_at DESC
    ''', (responder_id, responder_id)).fetchall()
    conn.close()
    return assignments


# ═══════════════════════════════════════════════
#  NOTIFICATION OPERATIONS
# ═══════════════════════════════════════════════

def create_notification(user_id, title, message, notif_type='info'):
    """Create a new notification."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO notifications (user_id, title, message, type)
        VALUES (?, ?, ?, ?)
    ''', (user_id, title, message, notif_type))
    conn.commit()
    conn.close()


def get_notifications(user_id, unread_only=False, limit=20):
    """Fetch notifications for a user."""
    conn = get_db_connection()
    query = 'SELECT * FROM notifications WHERE user_id = ?'
    params = [user_id]
    if unread_only:
        query += ' AND is_read = 0'
    query += ' ORDER BY created_at DESC LIMIT ?'
    params.append(limit)
    notifications = conn.execute(query, params).fetchall()
    conn.close()
    return notifications


def mark_notification_read(notification_id):
    """Mark a notification as read."""
    conn = get_db_connection()
    conn.execute('UPDATE notifications SET is_read = 1 WHERE id = ?', (notification_id,))
    conn.commit()
    conn.close()


def get_unread_count(user_id):
    """Get unread notification count for a user."""
    conn = get_db_connection()
    count = conn.execute(
        'SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0', (user_id,)
    ).fetchone()[0]
    conn.close()
    return count


# ═══════════════════════════════════════════════
#  ACTIVITY LOG OPERATIONS
# ═══════════════════════════════════════════════

def log_activity(user_id, action, details='', ip_address=''):
    """Log a user activity."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO activity_logs (user_id, action, details, ip_address)
        VALUES (?, ?, ?, ?)
    ''', (user_id, action, details, ip_address))
    conn.commit()
    conn.close()


def get_activity_logs(user_id=None, limit=50):
    """Fetch activity logs, optionally filtered by user."""
    conn = get_db_connection()
    query = '''
        SELECT al.*, u.full_name, u.role
        FROM activity_logs al
        LEFT JOIN users u ON al.user_id = u.id
    '''
    params = []
    if user_id:
        query += ' WHERE al.user_id = ?'
        params.append(user_id)
    query += ' ORDER BY al.created_at DESC LIMIT ?'
    params.append(limit)
    logs = conn.execute(query, params).fetchall()
    conn.close()
    return logs


# ═══════════════════════════════════════════════
#  EMERGENCY HISTORY OPERATIONS
# ═══════════════════════════════════════════════

def add_history_entry(incident_id, status, note='', updated_by=None):
    """Add an entry to the emergency timeline."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO emergency_history (incident_id, status, note, updated_by)
        VALUES (?, ?, ?, ?)
    ''', (incident_id, status, note, updated_by))
    conn.commit()
    conn.close()


def get_incident_timeline(incident_id):
    """Get the full timeline for an incident."""
    conn = get_db_connection()
    timeline = conn.execute('''
        SELECT eh.*, u.full_name as updated_by_name
        FROM emergency_history eh
        LEFT JOIN users u ON eh.updated_by = u.id
        WHERE eh.incident_id = ?
        ORDER BY eh.created_at ASC
    ''', (incident_id,)).fetchall()
    conn.close()
    return timeline


# ═══════════════════════════════════════════════
#  RELIEF CENTER OPERATIONS
# ═══════════════════════════════════════════════

def get_relief_centers():
    """Fetch all active relief centers."""
    conn = get_db_connection()
    centers = conn.execute('SELECT * FROM relief_centers WHERE is_active = 1').fetchall()
    conn.close()
    return centers


def get_helpline_numbers():
    """Fetch all active helpline numbers."""
    conn = get_db_connection()
    helplines = conn.execute('SELECT * FROM helpline_numbers WHERE is_active = 1 ORDER BY category').fetchall()
    conn.close()
    return helplines

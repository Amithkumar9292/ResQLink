"""
ResQLink - Admin Dashboard Routes
====================================
TAB 3: Administrator and District Admin features including
analytics, map, charts, user/agency/resource management,
report export, and disaster simulation.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, jsonify, send_file)
from datetime import datetime

from routes.auth import login_required, role_required
from models import (
    get_all_incidents, get_incident_by_id, get_incident_statistics,
    get_all_users, create_user, update_user, delete_user,
    get_all_agencies, create_agency, update_agency, get_agency_performance,
    get_all_resources, get_resource_summary, update_resource,
    get_activity_logs, create_notification, log_activity,
    add_history_entry, update_incident, create_assignment,
    get_relief_centers, get_helpline_numbers, get_incident_timeline
)
from utils import (
    generate_pdf_report, generate_csv_report, generate_excel_report,
    get_simulated_weather, get_simulated_news, generate_simulated_disaster,
    calculate_priority_score, find_nearest_agency, get_recommended_agency_type
)

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/')
@login_required
@role_required('district_admin', 'administrator')
def dashboard():
    """Main Admin Dashboard page (TAB 3)."""
    # Get statistics
    stats = get_incident_statistics()

    # Get all incidents for the map
    all_incidents, total = get_all_incidents(per_page=1000)

    # Get agency performance
    performance = get_agency_performance()

    # Get resource summary
    resources = get_resource_summary()
    all_resources = get_all_resources()

    # Get agencies for the map
    agencies = get_all_agencies()

    # Get relief centers
    relief_centers = get_relief_centers()

    # Get recent activity
    activity_logs = get_activity_logs(limit=20)

    # Get weather & news
    weather = get_simulated_weather()
    news = get_simulated_news()

    # Get users for management
    users, user_count = get_all_users(per_page=100)

    return render_template('dashboard.html',
                           stats=stats,
                           incidents=all_incidents,
                           total_incidents=total,
                           performance=performance,
                           resources=resources,
                           all_resources=all_resources,
                           agencies=agencies,
                           relief_centers=relief_centers,
                           activity_logs=activity_logs,
                           weather=weather,
                           news=news,
                           users=users,
                           user_count=user_count)


# ═══════════════════════════════════════════════
#  REPORT EXPORT
# ═══════════════════════════════════════════════

@admin_bp.route('/export/pdf')
@login_required
@role_required('district_admin', 'administrator')
def export_pdf():
    """Export incident report as PDF."""
    incidents, _ = get_all_incidents(per_page=1000)
    stats = get_incident_statistics()

    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'resqlink_report_{timestamp}.pdf'
    filepath = generate_pdf_report(incidents, stats, filename)

    log_activity(session.get('user_id'), 'PDF Export',
                'Generated PDF report', request.remote_addr)

    return send_file(filepath, as_attachment=True, download_name=filename)


@admin_bp.route('/export/csv')
@login_required
@role_required('district_admin', 'administrator')
def export_csv():
    """Export incident data as CSV."""
    incidents, _ = get_all_incidents(per_page=10000)

    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'resqlink_data_{timestamp}.csv'
    filepath = generate_csv_report(incidents, filename)

    log_activity(session.get('user_id'), 'CSV Export',
                'Generated CSV report', request.remote_addr)

    return send_file(filepath, as_attachment=True, download_name=filename)


@admin_bp.route('/export/excel')
@login_required
@role_required('district_admin', 'administrator')
def export_excel():
    """Export comprehensive Excel report."""
    incidents, _ = get_all_incidents(per_page=10000)
    stats = get_incident_statistics()
    resources = get_all_resources()

    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'resqlink_report_{timestamp}.xlsx'
    filepath = generate_excel_report(incidents, stats, resources, filename)

    log_activity(session.get('user_id'), 'Excel Export',
                'Generated Excel report', request.remote_addr)

    return send_file(filepath, as_attachment=True, download_name=filename)


# ═══════════════════════════════════════════════
#  USER MANAGEMENT
# ═══════════════════════════════════════════════

@admin_bp.route('/users', methods=['GET'])
@login_required
@role_required('administrator')
def list_users():
    """Get all users with filtering."""
    role = request.args.get('role', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)

    users, total = get_all_users(role=role or None, page=page, search=search)
    return jsonify({
        'users': [dict(u) for u in users],
        'total': total,
        'page': page,
        'pages': max(1, (total + 9) // 10)
    })


@admin_bp.route('/users/create', methods=['POST'])
@login_required
@role_required('administrator')
def create_new_user():
    """Create a new user."""
    data = request.form
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'citizen')
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    agency_id = data.get('agency_id', type=int)

    if not username or not password or not full_name:
        return jsonify({'success': False, 'message': 'Username, password, and name required'}), 400

    from models import get_user_by_username
    if get_user_by_username(username):
        return jsonify({'success': False, 'message': 'Username already exists'}), 400

    user_id = create_user(username, password, role, full_name, phone, email, agency_id)

    log_activity(session.get('user_id'), 'User Created',
                f'Created user: {username} ({role})', request.remote_addr)

    return jsonify({'success': True, 'message': f'User {username} created', 'user_id': user_id})


@admin_bp.route('/users/update/<int:user_id>', methods=['POST'])
@login_required
@role_required('administrator')
def update_existing_user(user_id):
    """Update an existing user."""
    data = request.form
    updates = {}
    for field in ['full_name', 'phone', 'email', 'role']:
        if field in data and data[field]:
            updates[field] = data[field]

    agency_id = data.get('agency_id')
    if agency_id:
        updates['agency_id'] = int(agency_id) if agency_id else None

    if 'is_active' in data:
        updates['is_active'] = int(data['is_active'])

    update_user(user_id, **updates)

    log_activity(session.get('user_id'), 'User Updated',
                f'Updated user #{user_id}', request.remote_addr)

    return jsonify({'success': True, 'message': 'User updated'})


@admin_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@login_required
@role_required('administrator')
def deactivate_user(user_id):
    """Deactivate a user."""
    delete_user(user_id)

    log_activity(session.get('user_id'), 'User Deactivated',
                f'Deactivated user #{user_id}', request.remote_addr)

    return jsonify({'success': True, 'message': 'User deactivated'})


# ═══════════════════════════════════════════════
#  AGENCY MANAGEMENT
# ═══════════════════════════════════════════════

@admin_bp.route('/agencies', methods=['GET'])
@login_required
@role_required('district_admin', 'administrator')
def list_agencies():
    """Get all agencies."""
    agencies = get_all_agencies()
    return jsonify({
        'agencies': [dict(a) for a in agencies]
    })


@admin_bp.route('/agencies/create', methods=['POST'])
@login_required
@role_required('administrator')
def create_new_agency():
    """Create a new agency."""
    data = request.form
    name = data.get('name', '').strip()
    agency_type = data.get('type', '').strip()
    address = data.get('address', '').strip()
    latitude = data.get('latitude', 0, type=float)
    longitude = data.get('longitude', 0, type=float)
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()

    if not name or not agency_type:
        return jsonify({'success': False, 'message': 'Name and type required'}), 400

    agency_id = create_agency(name, agency_type, address, latitude, longitude, phone, email)

    log_activity(session.get('user_id'), 'Agency Created',
                f'Created agency: {name} ({agency_type})', request.remote_addr)

    return jsonify({'success': True, 'message': f'Agency {name} created', 'agency_id': agency_id})


@admin_bp.route('/agencies/update/<int:agency_id>', methods=['POST'])
@login_required
@role_required('administrator')
def update_existing_agency(agency_id):
    """Update an existing agency."""
    data = request.form
    updates = {}
    for field in ['name', 'type', 'address', 'phone', 'email']:
        if field in data and data[field]:
            updates[field] = data[field]
    for field in ['latitude', 'longitude']:
        if field in data and data[field]:
            updates[field] = float(data[field])
    if 'is_active' in data:
        updates['is_active'] = int(data['is_active'])

    update_agency(agency_id, **updates)

    log_activity(session.get('user_id'), 'Agency Updated',
                f'Updated agency #{agency_id}', request.remote_addr)

    return jsonify({'success': True, 'message': 'Agency updated'})


# ═══════════════════════════════════════════════
#  RESOURCE MANAGEMENT
# ═══════════════════════════════════════════════

@admin_bp.route('/resources', methods=['GET'])
@login_required
@role_required('district_admin', 'administrator')
def list_resources():
    """Get all resources."""
    resources = get_all_resources()
    summary = get_resource_summary()
    return jsonify({
        'resources': [dict(r) for r in resources],
        'summary': summary
    })


@admin_bp.route('/resources/update/<int:resource_id>', methods=['POST'])
@login_required
@role_required('district_admin', 'administrator')
def admin_update_resource(resource_id):
    """Update a resource."""
    available = request.form.get('available', type=int)
    in_use = request.form.get('in_use', type=int)
    total = request.form.get('total', type=int)

    update_resource(resource_id, available=available, in_use=in_use, total=total)

    log_activity(session.get('user_id'), 'Resource Updated',
                f'Resource #{resource_id} updated', request.remote_addr)

    return jsonify({'success': True, 'message': 'Resource updated'})


# ═══════════════════════════════════════════════
#  DISASTER SIMULATION
# ═══════════════════════════════════════════════

@admin_bp.route('/simulate', methods=['POST'])
@login_required
@role_required('administrator')
def simulate_disaster():
    """
    Simulate a disaster event for testing purposes.
    Creates a realistic incident with AI scoring and auto-assignment.
    """
    disaster = generate_simulated_disaster()

    # Calculate priority
    priority_score, priority_level = calculate_priority_score(
        emergency_type=disaster['emergency_type'],
        num_victims=disaster['num_victims'],
        severity=disaster['severity'],
        weather=disaster['weather']
    )

    # Use admin as the citizen for simulation
    admin_id = session.get('user_id')

    from models import create_incident
    incident_id = create_incident(
        citizen_id=admin_id,
        emergency_type=disaster['emergency_type'],
        description=f"[SIMULATION] {disaster['description']}",
        latitude=disaster['latitude'],
        longitude=disaster['longitude'],
        address=f'Simulated Location ({disaster["latitude"]:.4f}, {disaster["longitude"]:.4f})',
        num_victims=disaster['num_victims'],
        severity=disaster['severity'],
        priority_score=priority_score,
        priority_level=priority_level,
        weather=disaster['weather']
    )

    add_history_entry(incident_id, 'Pending',
                     f'[SIMULATION] {disaster["emergency_type"]} disaster simulated', admin_id)

    # Auto-assign nearest agency
    agencies = get_all_agencies()
    recommended = get_recommended_agency_type(disaster['emergency_type'])
    nearest = find_nearest_agency(disaster['latitude'], disaster['longitude'], agencies, recommended)

    if nearest:
        update_incident(incident_id, assigned_agency_id=nearest['id'], status='Assigned')
        create_assignment(incident_id, nearest['id'])
        add_history_entry(incident_id, 'Assigned',
                         f'Auto-assigned to {nearest["name"]}', admin_id)

    log_activity(admin_id, 'Disaster Simulation',
                f'Simulated {disaster["emergency_type"]} - Incident #{incident_id}',
                request.remote_addr)

    return jsonify({
        'success': True,
        'incident_id': incident_id,
        'disaster': disaster,
        'priority_score': priority_score,
        'priority_level': priority_level,
        'assigned_agency': nearest['name'] if nearest else None,
        'message': f'Simulated {disaster["emergency_type"]} disaster created!'
    })


# ═══════════════════════════════════════════════
#  ACTIVITY LOGS
# ═══════════════════════════════════════════════

@admin_bp.route('/logs')
@login_required
@role_required('district_admin', 'administrator')
def get_logs():
    """Get activity logs."""
    limit = request.args.get('limit', 50, type=int)
    logs = get_activity_logs(limit=limit)
    return jsonify({
        'logs': [dict(l) for l in logs]
    })

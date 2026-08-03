"""
ResQLink - Agency Response Center Routes
==========================================
TAB 2: Responder-facing features for Police, Hospital,
Fire Department, and NDRF personnel.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, jsonify)
from datetime import datetime

from routes.auth import login_required, role_required
from models import (
    get_all_incidents, get_incident_by_id, update_incident,
    get_resources_by_agency, update_resource, get_all_resources,
    create_assignment, update_assignment_status,
    get_assignments_for_responder, get_assignments_for_incident,
    create_notification, log_activity, add_history_entry,
    get_incident_timeline, get_incident_statistics,
    get_user_by_id, get_all_agencies
)
from utils import (
    generate_pdf_report, generate_csv_report,
    simulate_email_notification, simulate_sms_notification,
    get_simulated_weather, get_status_color, get_priority_color
)

responder_bp = Blueprint('responder', __name__)


@responder_bp.route('/')
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf')
def response_center():
    """Main Agency Response Center page (TAB 2)."""
    user_id = session.get('user_id')
    role = session.get('role')
    agency_id = session.get('agency_id')

    # Get filter parameters
    status_filter = request.args.get('status', '')
    priority_filter = request.args.get('priority', '')
    emergency_type = request.args.get('type', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)

    # Fetch incidents (all for responders to view)
    incidents, total = get_all_incidents(
        status=status_filter or None,
        priority=priority_filter or None,
        emergency_type=emergency_type or None,
        search=search,
        page=page,
        per_page=10,
        sort_by='priority_score',
        sort_order='DESC'
    )

    # Get resources for the responder's agency
    resources = []
    if agency_id:
        resources = get_resources_by_agency(agency_id)

    # Get assignments for this responder
    my_assignments = get_assignments_for_responder(user_id)

    # Get weather
    weather = get_simulated_weather()

    # All agencies for assignment dropdown
    agencies = get_all_agencies()

    return render_template('responder.html',
                           incidents=incidents,
                           total_incidents=total,
                           resources=resources,
                           my_assignments=my_assignments,
                           weather=weather,
                           agencies=agencies,
                           current_page=page,
                           total_pages=max(1, (total + 9) // 10),
                           status_filter=status_filter,
                           priority_filter=priority_filter,
                           type_filter=emergency_type,
                           search=search)


@responder_bp.route('/accept/<int:incident_id>', methods=['POST'])
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf')
def accept_mission(incident_id):
    """Accept an assigned incident."""
    user_id = session.get('user_id')
    agency_id = session.get('agency_id')

    incident = get_incident_by_id(incident_id)
    if not incident:
        return jsonify({'success': False, 'message': 'Incident not found'}), 404

    # Create or update assignment
    assignments = get_assignments_for_incident(incident_id)
    if assignments:
        # Update existing assignment
        from database import get_db_connection
        conn = get_db_connection()
        conn.execute(
            "UPDATE assignments SET responder_id = ?, status = 'Accepted', accepted_at = datetime('now') WHERE incident_id = ? AND agency_id = ?",
            (user_id, incident_id, agency_id)
        )
        conn.commit()
        conn.close()
    else:
        # Create new assignment
        assignment_id = create_assignment(incident_id, agency_id, user_id)
        update_assignment_status(assignment_id, 'Accepted')

    # Update incident status
    update_incident(incident_id, status='Accepted')
    add_history_entry(incident_id, 'Accepted',
                     f'Mission accepted by {session.get("full_name")}', user_id)

    # Notify citizen
    if incident['citizen_id']:
        create_notification(
            incident['citizen_id'],
            '✅ Responder Assigned',
            f'Your emergency #{incident_id} has been accepted by {session.get("full_name")}. Help is on the way!',
            'success'
        )

    log_activity(user_id, 'Mission Accepted',
                f'Accepted incident #{incident_id}', request.remote_addr)

    return jsonify({'success': True, 'message': 'Mission accepted successfully'})


@responder_bp.route('/status/<int:incident_id>', methods=['POST'])
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf')
def update_status(incident_id):
    """Update incident status through the mission workflow."""
    user_id = session.get('user_id')
    new_status = request.form.get('status', '')
    notes = request.form.get('notes', '')

    valid_statuses = ['Accepted', 'On The Way', 'Reached', 'Rescue Completed']
    if new_status not in valid_statuses:
        return jsonify({'success': False, 'message': 'Invalid status'}), 400

    incident = get_incident_by_id(incident_id)
    if not incident:
        return jsonify({'success': False, 'message': 'Incident not found'}), 404

    # Update incident
    update_data = {'status': new_status}
    if new_status == 'Rescue Completed':
        update_data['resolved_at'] = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    update_incident(incident_id, **update_data)

    # Update assignment
    from database import get_db_connection
    conn = get_db_connection()
    assignment = conn.execute(
        'SELECT id FROM assignments WHERE incident_id = ? ORDER BY created_at DESC LIMIT 1',
        (incident_id,)
    ).fetchone()
    conn.close()

    if assignment:
        update_assignment_status(assignment['id'], new_status, notes)

    # Add timeline entry
    status_messages = {
        'Accepted': f'Mission accepted by {session.get("full_name")}',
        'On The Way': f'{session.get("full_name")} is on the way to the location',
        'Reached': f'{session.get("full_name")} has reached the location',
        'Rescue Completed': f'Rescue operation completed by {session.get("full_name")}'
    }
    add_history_entry(incident_id, new_status,
                     notes or status_messages.get(new_status, ''), user_id)

    # Notify citizen
    if incident['citizen_id']:
        notification_messages = {
            'On The Way': ('🚗 Help On The Way', f'Responder is en route to your location for emergency #{incident_id}.'),
            'Reached': ('📍 Responder Arrived', f'Rescue team has arrived at your location for emergency #{incident_id}.'),
            'Rescue Completed': ('✅ Rescue Completed', f'Emergency #{incident_id} has been resolved. Stay safe!'),
        }
        if new_status in notification_messages:
            title, message = notification_messages[new_status]
            create_notification(incident['citizen_id'], title, message, 'success')

            # Simulate SMS
            simulate_sms_notification(
                incident['citizen_phone'] or '1234567890',
                f'[ResQLink] {title}: {message}'
            )

    log_activity(user_id, f'Status Update: {new_status}',
                f'Incident #{incident_id} - {notes}', request.remote_addr)

    return jsonify({'success': True, 'message': f'Status updated to {new_status}'})


@responder_bp.route('/assign/<int:incident_id>', methods=['POST'])
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf', 'district_admin', 'administrator')
def assign_responder(incident_id):
    """Manually assign an incident to a specific agency."""
    agency_id = request.form.get('agency_id', type=int)
    user_id = session.get('user_id')

    if not agency_id:
        return jsonify({'success': False, 'message': 'Agency ID required'}), 400

    incident = get_incident_by_id(incident_id)
    if not incident:
        return jsonify({'success': False, 'message': 'Incident not found'}), 404

    # Update incident
    update_incident(incident_id, assigned_agency_id=agency_id, status='Assigned')
    create_assignment(incident_id, agency_id)

    # Get agency name
    from models import get_agency_by_id
    agency = get_agency_by_id(agency_id)
    agency_name = agency['name'] if agency else f'Agency #{agency_id}'

    add_history_entry(incident_id, 'Assigned',
                     f'Manually assigned to {agency_name} by {session.get("full_name")}',
                     user_id)

    # Notify agency responders
    from database import get_db_connection
    conn = get_db_connection()
    responders = conn.execute(
        'SELECT id FROM users WHERE agency_id = ? AND is_active = 1', (agency_id,)
    ).fetchall()
    conn.close()

    for resp in responders:
        create_notification(
            resp['id'],
            f'🚨 New Assignment',
            f'Incident #{incident_id} ({incident["emergency_type"]}) assigned to your agency.',
            'warning'
        )

    log_activity(user_id, 'Manual Assignment',
                f'Incident #{incident_id} assigned to {agency_name}',
                request.remote_addr)

    return jsonify({'success': True, 'message': f'Incident assigned to {agency_name}'})


@responder_bp.route('/resources/update', methods=['POST'])
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf')
def update_resources():
    """Update resource counts for the responder's agency."""
    user_id = session.get('user_id')
    resource_id = request.form.get('resource_id', type=int)
    available = request.form.get('available', type=int)
    in_use = request.form.get('in_use', type=int)

    if not resource_id:
        return jsonify({'success': False, 'message': 'Resource ID required'}), 400

    update_resource(resource_id, available=available, in_use=in_use)

    log_activity(user_id, 'Resource Updated',
                f'Resource #{resource_id} updated: available={available}, in_use={in_use}',
                request.remote_addr)

    return jsonify({'success': True, 'message': 'Resource updated successfully'})


@responder_bp.route('/report/daily', methods=['GET'])
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf')
def daily_report():
    """Generate a daily report for the responder's agency."""
    agency_id = session.get('agency_id')

    # Get today's incidents for the agency
    incidents, total = get_all_incidents(agency_id=agency_id, per_page=1000)
    stats = get_incident_statistics()

    # Generate PDF
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'daily_report_{timestamp}.pdf'
    filepath = generate_pdf_report(incidents, stats, filename)

    from flask import send_file
    return send_file(filepath, as_attachment=True, download_name=filename)


@responder_bp.route('/timeline/<int:incident_id>')
@login_required
@role_required('police', 'fire', 'hospital', 'ndrf', 'district_admin', 'administrator')
def get_timeline(incident_id):
    """Get the emergency timeline for an incident."""
    timeline = get_incident_timeline(incident_id)
    return jsonify({
        'timeline': [dict(t) for t in timeline]
    })

"""
ResQLink - Citizen Portal Routes
===================================
TAB 1: Citizen-facing features including SOS submission,
request tracking, relief centers, helplines, and history.
"""

import os
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, jsonify, current_app)
from werkzeug.utils import secure_filename
from datetime import datetime

from routes.auth import login_required, role_required
from models import (
    create_incident, get_incident_by_id, get_all_incidents,
    get_incident_timeline, get_relief_centers, get_helpline_numbers,
    get_all_agencies, create_notification, log_activity,
    add_history_entry, update_incident, create_assignment
)
from utils import (
    calculate_priority_score, find_nearest_agency, get_recommended_agency_type,
    generate_qr_code, simulate_email_notification, simulate_sms_notification,
    get_simulated_weather, allowed_file
)

citizen_bp = Blueprint('citizen', __name__)


@citizen_bp.route('/')
@login_required
def citizen_portal():
    """Main citizen portal page (TAB 1)."""
    user_id = session.get('user_id')
    role = session.get('role')

    # Get citizen's incidents
    incidents, total = get_all_incidents(citizen_id=user_id, per_page=100)

    # Get relief centers and helplines
    relief_centers = get_relief_centers()
    helplines = get_helpline_numbers()

    # Get weather
    weather = get_simulated_weather()

    return render_template('citizen.html',
                           incidents=incidents,
                           total_incidents=total,
                           relief_centers=relief_centers,
                           helplines=helplines,
                           weather=weather)


@citizen_bp.route('/sos', methods=['POST'])
@login_required
def submit_sos():
    """
    Handle Emergency SOS submission.
    Processes form data, calculates AI priority, assigns nearest agency,
    generates QR code, and sends notifications.
    """
    user_id = session.get('user_id')

    # Extract form data
    emergency_type = request.form.get('emergency_type', 'Medical Emergency')
    description = request.form.get('description', '').strip()
    latitude = request.form.get('latitude', 0, type=float)
    longitude = request.form.get('longitude', 0, type=float)
    address = request.form.get('address', '').strip()
    num_victims = request.form.get('num_victims', 1, type=int)
    severity = request.form.get('severity', 5, type=int)
    is_offline = request.form.get('is_offline', 0, type=int)

    # Handle photo upload (optional)
    photo_filename = None
    if 'photo' in request.files:
        photo = request.files['photo']
        if photo and photo.filename and allowed_file(photo.filename):
            filename = secure_filename(f"sos_{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{photo.filename}")
            upload_dir = os.path.join(current_app.config.get('UPLOAD_FOLDER', 'static/uploads'), 'photos')
            os.makedirs(upload_dir, exist_ok=True)
            photo.save(os.path.join(upload_dir, filename))
            photo_filename = f'uploads/photos/{filename}'

    # Get simulated weather
    weather = get_simulated_weather(latitude, longitude)

    # Calculate AI priority score
    priority_score, priority_level = calculate_priority_score(
        emergency_type=emergency_type,
        num_victims=num_victims,
        severity=severity,
        created_at=datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        weather=weather['condition']
    )

    # Create the incident
    incident_id = create_incident(
        citizen_id=user_id,
        emergency_type=emergency_type,
        description=description,
        latitude=latitude,
        longitude=longitude,
        address=address,
        photo=photo_filename,
        num_victims=num_victims,
        severity=severity,
        priority_score=priority_score,
        priority_level=priority_level,
        weather=weather['condition'],
        is_offline=is_offline
    )

    # Generate QR code for emergency ID
    qr_data = f"RESQLINK-INCIDENT-{incident_id}|TYPE:{emergency_type}|PRIORITY:{priority_level}|LOC:{latitude},{longitude}"
    qr_filename = f"incident_{incident_id}.png"
    qr_path = generate_qr_code(qr_data, qr_filename)
    update_incident(incident_id, qr_code=qr_path)

    # Add timeline entry
    add_history_entry(incident_id, 'Pending', f'SOS submitted: {emergency_type}', user_id)

    # Auto-assign nearest agency
    agencies = get_all_agencies()
    recommended_type = get_recommended_agency_type(emergency_type)
    nearest = find_nearest_agency(latitude, longitude, agencies, recommended_type)

    if nearest:
        update_incident(incident_id, assigned_agency_id=nearest['id'], status='Assigned')
        assignment_id = create_assignment(incident_id, nearest['id'])
        add_history_entry(incident_id, 'Assigned',
                         f'Auto-assigned to {nearest["name"]}', user_id)

        # Notify agency responders
        from database import get_db_connection
        conn = get_db_connection()
        responders = conn.execute(
            'SELECT id, email, phone FROM users WHERE agency_id = ? AND is_active = 1',
            (nearest['id'],)
        ).fetchall()
        conn.close()

        for resp in responders:
            create_notification(
                resp['id'],
                f'🚨 New {priority_level} Emergency',
                f'{emergency_type} reported. Incident #{incident_id}. Priority: {priority_level}. '
                f'Location: {address or f"{latitude}, {longitude}"}',
                'danger' if priority_level == 'Critical' else 'warning'
            )
            # Simulate email/SMS
            simulate_email_notification(
                resp['email'] or 'responder@resqlink.in',
                f'Emergency Alert: {emergency_type} - Incident #{incident_id}',
                f'Priority: {priority_level}. Victims: {num_victims}. Location: {address}'
            )
            simulate_sms_notification(
                resp['phone'] or '1234567890',
                f'[ResQLink] {priority_level} {emergency_type} at {address or "reported location"}. Incident #{incident_id}'
            )

    # Notify citizen
    create_notification(
        user_id, '🆘 SOS Received',
        f'Your {emergency_type} emergency (#{incident_id}) has been received. '
        f'Priority: {priority_level}. {"Assigned to " + nearest["name"] if nearest else "Awaiting assignment."}',
        'success'
    )

    # Log activity
    log_activity(user_id, 'SOS Submitted',
                f'{emergency_type} - Priority: {priority_level} - Incident #{incident_id}',
                request.remote_addr)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'priority_score': priority_score,
            'priority_level': priority_level,
            'assigned_agency': nearest['name'] if nearest else None,
            'qr_code': qr_path
        })

    flash(f'Emergency SOS submitted! Incident #{incident_id} - Priority: {priority_level}', 'success')
    return redirect(url_for('citizen.citizen_portal'))


@citizen_bp.route('/incident/<int:incident_id>')
@login_required
def incident_detail(incident_id):
    """View detailed incident information with timeline."""
    incident = get_incident_by_id(incident_id)
    if not incident:
        flash('Incident not found.', 'danger')
        return redirect(url_for('citizen.citizen_portal'))

    # Security check: citizens can only view their own incidents
    if session.get('role') == 'citizen' and incident['citizen_id'] != session.get('user_id'):
        flash('Access denied.', 'danger')
        return redirect(url_for('citizen.citizen_portal'))

    timeline = get_incident_timeline(incident_id)

    return jsonify({
        'incident': dict(incident),
        'timeline': [dict(t) for t in timeline]
    })


@citizen_bp.route('/history')
@login_required
def citizen_history():
    """Get citizen's incident history."""
    user_id = session.get('user_id')
    page = request.args.get('page', 1, type=int)
    incidents, total = get_all_incidents(citizen_id=user_id, page=page, per_page=10)

    return jsonify({
        'incidents': [dict(i) for i in incidents],
        'total': total,
        'page': page,
        'pages': max(1, (total + 9) // 10)
    })

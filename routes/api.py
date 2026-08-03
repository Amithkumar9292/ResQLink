"""
ResQLink - REST API Routes
=============================
Provides AJAX endpoints for real-time data fetching,
map data, chart data, notifications, offline sync,
search, filter, and pagination.
"""

from flask import Blueprint, request, jsonify, session
from datetime import datetime

from routes.auth import login_required
from models import (
    get_all_incidents, get_incident_by_id, get_incident_statistics,
    get_incident_timeline, get_all_agencies, get_agency_performance,
    get_all_resources, get_resource_summary,
    get_notifications, mark_notification_read, get_unread_count,
    get_relief_centers, get_helpline_numbers,
    create_incident, update_incident, add_history_entry,
    create_notification, log_activity
)
from utils import (
    get_simulated_weather, get_simulated_news,
    calculate_priority_score, find_nearest_agency,
    get_recommended_agency_type
)

api_bp = Blueprint('api', __name__)


# ═══════════════════════════════════════════════
#  INCIDENT DATA API
# ═══════════════════════════════════════════════

@api_bp.route('/incidents')
@login_required
def get_incidents():
    """Get all incidents with filtering and pagination."""
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    emergency_type = request.args.get('type', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'DESC')

    incidents, total = get_all_incidents(
        status=status or None,
        priority=priority or None,
        emergency_type=emergency_type or None,
        search=search,
        page=page,
        per_page=per_page,
        sort_by=sort_by,
        sort_order=sort_order
    )

    return jsonify({
        'incidents': [dict(i) for i in incidents],
        'total': total,
        'page': page,
        'pages': max(1, (total + per_page - 1) // per_page)
    })


@api_bp.route('/incidents/<int:incident_id>')
@login_required
def get_incident(incident_id):
    """Get a single incident with timeline."""
    incident = get_incident_by_id(incident_id)
    if not incident:
        return jsonify({'error': 'Incident not found'}), 404

    timeline = get_incident_timeline(incident_id)

    return jsonify({
        'incident': dict(incident),
        'timeline': [dict(t) for t in timeline]
    })


@api_bp.route('/statistics')
@login_required
def get_statistics():
    """Get dashboard statistics."""
    stats = get_incident_statistics()
    return jsonify(stats)


# ═══════════════════════════════════════════════
#  MAP DATA API
# ═══════════════════════════════════════════════

@api_bp.route('/map/data')
@login_required
def get_map_data():
    """
    Get all map markers: incidents, agencies, relief centers.
    Returns GeoJSON-compatible data for Leaflet.
    """
    # Active incidents
    incidents, _ = get_all_incidents(per_page=1000)
    incident_markers = []
    for inc in incidents:
        inc_dict = dict(inc)
        if inc_dict.get('latitude') and inc_dict.get('longitude'):
            incident_markers.append({
                'id': inc_dict['id'],
                'type': 'incident',
                'emergency_type': inc_dict['emergency_type'],
                'status': inc_dict['status'],
                'priority': inc_dict['priority_level'],
                'latitude': inc_dict['latitude'],
                'longitude': inc_dict['longitude'],
                'address': inc_dict.get('address', ''),
                'description': inc_dict.get('description', ''),
                'citizen_name': inc_dict.get('citizen_name', ''),
                'created_at': inc_dict.get('created_at', ''),
            })

    # Agencies
    agencies = get_all_agencies()
    agency_markers = []
    for ag in agencies:
        ag_dict = dict(ag)
        if ag_dict.get('latitude') and ag_dict.get('longitude'):
            agency_markers.append({
                'id': ag_dict['id'],
                'type': 'agency',
                'agency_type': ag_dict['type'],
                'name': ag_dict['name'],
                'latitude': ag_dict['latitude'],
                'longitude': ag_dict['longitude'],
                'address': ag_dict.get('address', ''),
                'phone': ag_dict.get('phone', ''),
            })

    # Relief centers
    centers = get_relief_centers()
    center_markers = []
    for c in centers:
        c_dict = dict(c)
        if c_dict.get('latitude') and c_dict.get('longitude'):
            center_markers.append({
                'id': c_dict['id'],
                'type': 'relief',
                'center_type': c_dict['type'],
                'name': c_dict['name'],
                'latitude': c_dict['latitude'],
                'longitude': c_dict['longitude'],
                'address': c_dict.get('address', ''),
                'capacity': c_dict.get('capacity', 0),
                'current_occupancy': c_dict.get('current_occupancy', 0),
            })

    return jsonify({
        'incidents': incident_markers,
        'agencies': agency_markers,
        'relief_centers': center_markers
    })


# ═══════════════════════════════════════════════
#  CHART DATA API
# ═══════════════════════════════════════════════

@api_bp.route('/charts/category')
@login_required
def chart_category_distribution():
    """Get disaster category distribution data for Chart.js."""
    stats = get_incident_statistics()
    return jsonify({
        'labels': [item['emergency_type'] for item in stats.get('by_type', [])],
        'data': [item['count'] for item in stats.get('by_type', [])],
    })


@api_bp.route('/charts/timeline')
@login_required
def chart_incident_timeline():
    """Get incident timeline data for Chart.js (last 7 days)."""
    stats = get_incident_statistics()
    return jsonify({
        'labels': [item['day'] for item in stats.get('daily', [])],
        'data': [item['count'] for item in stats.get('daily', [])],
    })


@api_bp.route('/charts/performance')
@login_required
def chart_agency_performance():
    """Get agency performance data for Chart.js."""
    performance = get_agency_performance()
    return jsonify({
        'labels': [p['name'] for p in performance],
        'resolved': [p.get('resolved', 0) or 0 for p in performance],
        'active': [p.get('active', 0) or 0 for p in performance],
        'avg_response': [round(p.get('avg_response_min', 0) or 0, 1) for p in performance],
    })


@api_bp.route('/charts/resources')
@login_required
def chart_resource_consumption():
    """Get resource consumption data for Chart.js."""
    summary = get_resource_summary()
    return jsonify({
        'labels': [s['resource_type'] for s in summary],
        'available': [s['available'] for s in summary],
        'in_use': [s['in_use'] for s in summary],
        'total': [s['total'] for s in summary],
    })


@api_bp.route('/charts/heatmap')
@login_required
def chart_heatmap():
    """Get heatmap data for incidents (lat/lon/intensity)."""
    incidents, _ = get_all_incidents(per_page=1000)
    heatmap_data = []
    for inc in incidents:
        inc_dict = dict(inc)
        if inc_dict.get('latitude') and inc_dict.get('longitude'):
            # Intensity based on priority
            intensity_map = {'Critical': 1.0, 'High': 0.75, 'Medium': 0.5, 'Low': 0.25}
            heatmap_data.append({
                'lat': inc_dict['latitude'],
                'lng': inc_dict['longitude'],
                'intensity': intensity_map.get(inc_dict.get('priority_level', 'Low'), 0.25)
            })
    return jsonify({'data': heatmap_data})


# ═══════════════════════════════════════════════
#  NOTIFICATION API
# ═══════════════════════════════════════════════

@api_bp.route('/notifications')
@login_required
def get_user_notifications():
    """Get notifications for the current user."""
    user_id = session.get('user_id')
    unread_only = request.args.get('unread', 'false') == 'true'
    limit = request.args.get('limit', 20, type=int)

    notifications = get_notifications(user_id, unread_only=unread_only, limit=limit)
    unread_count = get_unread_count(user_id)

    return jsonify({
        'notifications': [dict(n) for n in notifications],
        'unread_count': unread_count
    })


@api_bp.route('/notifications/read/<int:notification_id>', methods=['POST'])
@login_required
def read_notification(notification_id):
    """Mark a notification as read."""
    mark_notification_read(notification_id)
    return jsonify({'success': True})


@api_bp.route('/notifications/read-all', methods=['POST'])
@login_required
def read_all_notifications():
    """Mark all notifications as read for the current user."""
    user_id = session.get('user_id')
    from database import get_db_connection
    conn = get_db_connection()
    conn.execute('UPDATE notifications SET is_read = 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})


# ═══════════════════════════════════════════════
#  OFFLINE SYNC API
# ═══════════════════════════════════════════════

@api_bp.route('/sync', methods=['POST'])
@login_required
def sync_offline_data():
    """
    Synchronize offline-stored requests.
    Accepts a batch of SOS requests that were saved locally.
    """
    user_id = session.get('user_id')
    data = request.get_json()

    if not data or 'requests' not in data:
        return jsonify({'success': False, 'message': 'No data to sync'}), 400

    synced = []
    errors = []

    for idx, req in enumerate(data['requests']):
        try:
            # Calculate priority
            priority_score, priority_level = calculate_priority_score(
                emergency_type=req.get('emergency_type', 'Medical Emergency'),
                num_victims=req.get('num_victims', 1),
                severity=req.get('severity', 5),
                weather=req.get('weather', 'Clear')
            )

            # Create incident
            incident_id = create_incident(
                citizen_id=user_id,
                emergency_type=req.get('emergency_type', 'Medical Emergency'),
                description=req.get('description', ''),
                latitude=req.get('latitude', 0),
                longitude=req.get('longitude', 0),
                address=req.get('address', ''),
                num_victims=req.get('num_victims', 1),
                severity=req.get('severity', 5),
                priority_score=priority_score,
                priority_level=priority_level,
                weather=req.get('weather', 'Clear'),
                is_offline=1
            )

            add_history_entry(incident_id, 'Pending',
                            f'Synced from offline queue (item #{idx + 1})', user_id)

            # Auto-assign
            agencies = get_all_agencies()
            recommended = get_recommended_agency_type(req.get('emergency_type', 'Medical Emergency'))
            nearest = find_nearest_agency(
                req.get('latitude', 0), req.get('longitude', 0),
                agencies, recommended
            )
            if nearest:
                update_incident(incident_id, assigned_agency_id=nearest['id'], status='Assigned')
                from models import create_assignment
                create_assignment(incident_id, nearest['id'])

            synced.append({
                'local_id': req.get('local_id', idx),
                'incident_id': incident_id,
                'priority': priority_level
            })

        except Exception as e:
            errors.append({
                'local_id': req.get('local_id', idx),
                'error': str(e)
            })

    log_activity(user_id, 'Offline Sync',
                f'Synced {len(synced)} requests, {len(errors)} errors',
                request.remote_addr)

    return jsonify({
        'success': True,
        'synced': synced,
        'errors': errors,
        'total_synced': len(synced),
        'total_errors': len(errors),
        'sync_time': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    })


# ═══════════════════════════════════════════════
#  WEATHER & NEWS API
# ═══════════════════════════════════════════════

@api_bp.route('/weather')
def get_weather():
    """Get simulated weather data."""
    lat = request.args.get('lat', 28.6139, type=float)
    lon = request.args.get('lon', 77.2090, type=float)
    weather = get_simulated_weather(lat, lon)
    return jsonify(weather)


@api_bp.route('/news')
def get_news():
    """Get simulated disaster news feed."""
    news = get_simulated_news()
    return jsonify({'articles': news})


# ═══════════════════════════════════════════════
#  SEARCH API
# ═══════════════════════════════════════════════

@api_bp.route('/search')
@login_required
def global_search():
    """Global search across incidents."""
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return jsonify({'results': []})

    incidents, total = get_all_incidents(search=query, per_page=20)
    results = []
    for inc in incidents:
        inc_dict = dict(inc)
        results.append({
            'id': inc_dict['id'],
            'type': 'incident',
            'title': f"#{inc_dict['id']} - {inc_dict['emergency_type']}",
            'subtitle': inc_dict.get('description', '')[:80],
            'status': inc_dict.get('status', ''),
            'priority': inc_dict.get('priority_level', ''),
        })

    return jsonify({'results': results, 'total': total})


# ═══════════════════════════════════════════════
#  HELPLINE / RELIEF API
# ═══════════════════════════════════════════════

@api_bp.route('/helplines')
def get_helplines():
    """Get all emergency helpline numbers."""
    helplines = get_helpline_numbers()
    return jsonify({'helplines': [dict(h) for h in helplines]})


@api_bp.route('/relief-centers')
def get_relief():
    """Get all relief centers."""
    centers = get_relief_centers()
    return jsonify({'centers': [dict(c) for c in centers]})

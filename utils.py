"""
ResQLink - Utilities Module
=============================
Contains the local AI priority scoring engine, nearest agency logic,
QR code generation, report generators (PDF/CSV/Excel),
email/SMS simulation, and weather/news simulation.
"""

import math
import random
import csv
import io
import os
import json
import qrcode
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.units import inch
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from config import Config


# ═══════════════════════════════════════════════
#  AI PRIORITY SCORING ENGINE (Local - No API)
# ═══════════════════════════════════════════════

# Weight configuration for each emergency type (higher = more severe)
EMERGENCY_TYPE_WEIGHTS = {
    'Building Collapse': 95,
    'Earthquake': 95,
    'Cyclone': 90,
    'Flood': 80,
    'Fire': 85,
    'Landslide': 80,
    'Road Accident': 70,
    'Medical Emergency': 75,
}

# Weather severity multipliers
WEATHER_MULTIPLIERS = {
    'Clear': 1.0,
    'Cloudy': 1.0,
    'Rainy': 1.15,
    'Stormy': 1.3,
    'Foggy': 1.1,
    'Extreme Heat': 1.2,
    'Extreme Cold': 1.2,
    'Cyclonic': 1.4,
}


def calculate_priority_score(emergency_type, num_victims=1, severity=5,
                              created_at=None, weather='Clear'):
    """
    Calculate AI-based priority score for an incident.

    Formula:
        score = (type_weight * 0.30) + (victim_score * 0.25) +
                (severity_score * 0.20) + (time_score * 0.15) +
                (weather_score * 0.10)

    Args:
        emergency_type: Type of emergency (Fire, Flood, etc.)
        num_victims: Number of victims/people affected
        severity: Severity scale 1-10
        created_at: When the incident was created (for time decay)
        weather: Current weather condition

    Returns:
        tuple: (priority_score, priority_level)
    """
    # 1. Emergency type weight (0-100) → contributes 30%
    type_weight = EMERGENCY_TYPE_WEIGHTS.get(emergency_type, 50)

    # 2. Victim count score (logarithmic scaling) → contributes 25%
    # log2(victims + 1) * 20, capped at 100
    victim_score = min(math.log2(max(num_victims, 1) + 1) * 20, 100)

    # 3. Severity score (linear 1-10 mapped to 0-100) → contributes 20%
    severity_score = min(max(severity, 1), 10) * 10

    # 4. Time decay score (older incidents get higher priority) → contributes 15%
    if created_at:
        if isinstance(created_at, str):
            try:
                created_at = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                created_at = datetime.utcnow()
        elapsed_minutes = (datetime.utcnow() - created_at).total_seconds() / 60
        # Increases logarithmically: more wait = higher score
        time_score = min(math.log2(max(elapsed_minutes, 1) + 1) * 10, 100)
    else:
        time_score = 50  # Default for new incidents

    # 5. Weather multiplier → contributes 10%
    weather_mult = WEATHER_MULTIPLIERS.get(weather, 1.0)
    weather_score = min(50 * weather_mult, 100)

    # Weighted sum
    raw_score = (
        type_weight * 0.30 +
        victim_score * 0.25 +
        severity_score * 0.20 +
        time_score * 0.15 +
        weather_score * 0.10
    )

    # Clamp to 0-100
    priority_score = round(min(max(raw_score, 0), 100), 1)

    # Classify priority level
    if priority_score >= 80:
        priority_level = 'Critical'
    elif priority_score >= 60:
        priority_level = 'High'
    elif priority_score >= 40:
        priority_level = 'Medium'
    else:
        priority_level = 'Low'

    return priority_score, priority_level


def auto_classify_emergency(description):
    """
    Simple keyword-based classifier for emergency descriptions.
    Returns a suggested emergency type based on keywords found.
    """
    description_lower = description.lower() if description else ''
    keyword_map = {
        'Fire': ['fire', 'burn', 'blaze', 'flames', 'smoke', 'arson'],
        'Flood': ['flood', 'water', 'drowning', 'submerged', 'waterlogging'],
        'Earthquake': ['earthquake', 'tremor', 'seismic', 'quake', 'shaking'],
        'Road Accident': ['accident', 'collision', 'crash', 'vehicle', 'hit and run', 'road'],
        'Medical Emergency': ['heart attack', 'stroke', 'medical', 'injury', 'bleeding', 'unconscious', 'breathing'],
        'Building Collapse': ['collapse', 'building', 'structure', 'rubble', 'trapped'],
        'Landslide': ['landslide', 'mudslide', 'slope', 'hill', 'debris'],
        'Cyclone': ['cyclone', 'hurricane', 'storm', 'wind', 'typhoon'],
    }
    for etype, keywords in keyword_map.items():
        for kw in keywords:
            if kw in description_lower:
                return etype
    return 'Medical Emergency'  # Default fallback


# ═══════════════════════════════════════════════
#  NEAREST AGENCY LOGIC (Haversine Formula)
# ═══════════════════════════════════════════════

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great-circle distance between two points
    on Earth using the Haversine formula.

    Returns distance in kilometers.
    """
    R = 6371  # Earth's radius in km
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return R * c


def find_nearest_agency(incident_lat, incident_lon, agencies, agency_type=None):
    """
    Find the nearest agency to an incident location.

    Args:
        incident_lat: Incident latitude
        incident_lon: Incident longitude
        agencies: List of agency records (dict-like with lat/lon)
        agency_type: Optional filter for specific agency type

    Returns:
        The nearest agency record or None
    """
    nearest = None
    min_dist = float('inf')

    for agency in agencies:
        if agency_type and agency['type'] != agency_type:
            continue
        if not agency['latitude'] or not agency['longitude']:
            continue

        dist = haversine_distance(
            incident_lat, incident_lon,
            agency['latitude'], agency['longitude']
        )
        if dist < min_dist:
            min_dist = dist
            nearest = agency

    return nearest


def get_recommended_agency_type(emergency_type):
    """
    Determine the best agency type based on emergency type.
    """
    agency_map = {
        'Fire': 'Fire Department',
        'Flood': 'NDRF',
        'Earthquake': 'NDRF',
        'Road Accident': 'Police',
        'Medical Emergency': 'Hospital',
        'Building Collapse': 'NDRF',
        'Landslide': 'NDRF',
        'Cyclone': 'NDRF',
    }
    return agency_map.get(emergency_type, 'Police')


# ═══════════════════════════════════════════════
#  QR CODE GENERATION
# ═══════════════════════════════════════════════

def generate_qr_code(data, filename):
    """
    Generate a QR code image for emergency ID.

    Args:
        data: String data to encode in QR
        filename: Output filename (without path)

    Returns:
        Path to the generated QR code image
    """
    qr_dir = os.path.join(Config.UPLOAD_FOLDER, 'qrcodes')
    os.makedirs(qr_dir, exist_ok=True)

    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#00d4ff", back_color="#0a0e27")
    filepath = os.path.join(qr_dir, filename)
    img.save(filepath)

    return f'uploads/qrcodes/{filename}'


# ═══════════════════════════════════════════════
#  REPORT GENERATORS
# ═══════════════════════════════════════════════

def generate_pdf_report(incidents, stats, filename='report.pdf'):
    """
    Generate a comprehensive PDF report using ReportLab.
    Returns the file path of the generated PDF.
    """
    report_dir = os.path.join(Config.UPLOAD_FOLDER, 'reports')
    os.makedirs(report_dir, exist_ok=True)
    filepath = os.path.join(report_dir, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4,
                            topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Title'],
        fontSize=24, textColor=colors.HexColor('#00d4ff'),
        spaceAfter=20
    )
    heading_style = ParagraphStyle(
        'CustomHeading', parent=styles['Heading2'],
        fontSize=16, textColor=colors.HexColor('#ff6b35'),
        spaceBefore=15, spaceAfter=10
    )
    body_style = ParagraphStyle(
        'CustomBody', parent=styles['Normal'],
        fontSize=10, textColor=colors.HexColor('#333333'),
        spaceAfter=6
    )

    elements = []

    # Title
    elements.append(Paragraph('ResQLink - Disaster Coordination Report', title_style))
    elements.append(Paragraph(
        f'Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', body_style
    ))
    elements.append(Spacer(1, 20))

    # Statistics summary
    elements.append(Paragraph('Dashboard Statistics', heading_style))
    stat_data = [
        ['Metric', 'Value'],
        ['Total Incidents', str(stats.get('total', 0))],
        ['Pending', str(stats.get('pending', 0))],
        ['Active (In Progress)', str(stats.get('assigned', 0))],
        ['Resolved', str(stats.get('resolved', 0))],
        ['Critical', str(stats.get('critical', 0))],
        ['Avg Response Time', f"{stats.get('avg_response_time', 0)} min"],
    ]
    stat_table = Table(stat_data, colWidths=[250, 200])
    stat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0a0e27')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f0f4f8')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
    ]))
    elements.append(stat_table)
    elements.append(Spacer(1, 20))

    # Incidents table
    elements.append(Paragraph('Incident Details', heading_style))
    inc_header = ['ID', 'Type', 'Priority', 'Status', 'Location', 'Date']
    inc_data = [inc_header]
    for inc in incidents[:50]:  # Limit to 50 rows for PDF
        inc_dict = dict(inc) if not isinstance(inc, dict) else inc
        inc_data.append([
            str(inc_dict.get('id', '')),
            inc_dict.get('emergency_type', ''),
            inc_dict.get('priority_level', ''),
            inc_dict.get('status', ''),
            (inc_dict.get('address', '') or '')[:30],
            (inc_dict.get('created_at', '') or '')[:16],
        ])

    inc_table = Table(inc_data, colWidths=[40, 90, 60, 90, 120, 100])
    inc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0a0e27')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
    ]))
    elements.append(inc_table)

    doc.build(elements)
    return filepath


def generate_csv_report(incidents, filename='report.csv'):
    """Generate a CSV report of incidents."""
    report_dir = os.path.join(Config.UPLOAD_FOLDER, 'reports')
    os.makedirs(report_dir, exist_ok=True)
    filepath = os.path.join(report_dir, filename)

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'ID', 'Emergency Type', 'Description', 'Latitude', 'Longitude',
            'Address', 'Victims', 'Severity', 'Priority Score', 'Priority Level',
            'Status', 'Weather', 'Created At', 'Resolved At'
        ])
        for inc in incidents:
            inc_dict = dict(inc) if not isinstance(inc, dict) else inc
            writer.writerow([
                inc_dict.get('id', ''),
                inc_dict.get('emergency_type', ''),
                inc_dict.get('description', ''),
                inc_dict.get('latitude', ''),
                inc_dict.get('longitude', ''),
                inc_dict.get('address', ''),
                inc_dict.get('num_victims', ''),
                inc_dict.get('severity', ''),
                inc_dict.get('priority_score', ''),
                inc_dict.get('priority_level', ''),
                inc_dict.get('status', ''),
                inc_dict.get('weather_condition', ''),
                inc_dict.get('created_at', ''),
                inc_dict.get('resolved_at', ''),
            ])
    return filepath


def generate_excel_report(incidents, stats, resources, filename='report.xlsx'):
    """Generate a multi-sheet Excel report."""
    report_dir = os.path.join(Config.UPLOAD_FOLDER, 'reports')
    os.makedirs(report_dir, exist_ok=True)
    filepath = os.path.join(report_dir, filename)

    wb = Workbook()

    # ── Sheet 1: Statistics ──
    ws1 = wb.active
    ws1.title = 'Statistics'
    header_font = Font(name='Calibri', bold=True, size=12, color='FFFFFF')
    header_fill = PatternFill(start_color='0A0E27', end_color='0A0E27', fill_type='solid')
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    ws1.append(['ResQLink - Disaster Coordination Report'])
    ws1.merge_cells('A1:B1')
    ws1['A1'].font = Font(name='Calibri', bold=True, size=16, color='00D4FF')
    ws1.append([f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'])
    ws1.append([])

    stat_headers = ['Metric', 'Value']
    ws1.append(stat_headers)
    for cell in ws1[4]:
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border

    stat_rows = [
        ('Total Incidents', stats.get('total', 0)),
        ('Pending', stats.get('pending', 0)),
        ('Active', stats.get('assigned', 0)),
        ('Resolved', stats.get('resolved', 0)),
        ('Critical', stats.get('critical', 0)),
        ('Avg Response Time (min)', stats.get('avg_response_time', 0)),
    ]
    for row in stat_rows:
        ws1.append(row)

    ws1.column_dimensions['A'].width = 30
    ws1.column_dimensions['B'].width = 20

    # ── Sheet 2: Incidents ──
    ws2 = wb.create_sheet('Incidents')
    inc_headers = ['ID', 'Type', 'Description', 'Priority', 'Status', 'Victims',
                   'Severity', 'Address', 'Created', 'Resolved']
    ws2.append(inc_headers)
    for cell in ws2[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border

    for inc in incidents:
        inc_dict = dict(inc) if not isinstance(inc, dict) else inc
        ws2.append([
            inc_dict.get('id', ''),
            inc_dict.get('emergency_type', ''),
            (inc_dict.get('description', '') or '')[:80],
            inc_dict.get('priority_level', ''),
            inc_dict.get('status', ''),
            inc_dict.get('num_victims', ''),
            inc_dict.get('severity', ''),
            inc_dict.get('address', ''),
            inc_dict.get('created_at', ''),
            inc_dict.get('resolved_at', ''),
        ])

    for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']:
        ws2.column_dimensions[col].width = 18

    # ── Sheet 3: Resources ──
    ws3 = wb.create_sheet('Resources')
    res_headers = ['Agency', 'Type', 'Name', 'Total', 'Available', 'In Use']
    ws3.append(res_headers)
    for cell in ws3[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border

    for res in resources:
        res_dict = dict(res) if not isinstance(res, dict) else res
        ws3.append([
            res_dict.get('agency_name', ''),
            res_dict.get('resource_type', ''),
            res_dict.get('name', ''),
            res_dict.get('total', 0),
            res_dict.get('available', 0),
            res_dict.get('in_use', 0),
        ])

    for col in ['A', 'B', 'C', 'D', 'E', 'F']:
        ws3.column_dimensions[col].width = 20

    wb.save(filepath)
    return filepath


# ═══════════════════════════════════════════════
#  EMAIL / SMS NOTIFICATION SIMULATION
# ═══════════════════════════════════════════════

def simulate_email_notification(to_email, subject, body):
    """
    Simulate sending an email notification.
    In production, this would connect to an SMTP server.
    Here we log it to the database as a notification.
    """
    log_entry = {
        'type': 'email',
        'to': to_email,
        'subject': subject,
        'body': body,
        'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'status': 'delivered'  # Simulated success
    }
    print(f"[EMAIL SIM] To: {to_email} | Subject: {subject}")
    return log_entry


def simulate_sms_notification(to_phone, message):
    """
    Simulate sending an SMS notification.
    In production, this would use a service like Twilio.
    """
    log_entry = {
        'type': 'sms',
        'to': to_phone,
        'message': message,
        'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'status': 'delivered'  # Simulated success
    }
    print(f"[SMS SIM] To: {to_phone} | Message: {message[:50]}...")
    return log_entry


# ═══════════════════════════════════════════════
#  WEATHER SIMULATION
# ═══════════════════════════════════════════════

def get_simulated_weather(latitude=28.6139, longitude=77.2090):
    """
    Generate simulated weather data.
    No external API - fully local simulation.
    """
    conditions = ['Clear', 'Cloudy', 'Rainy', 'Stormy', 'Foggy', 'Extreme Heat']
    # Use time-based seed for consistent results within same hour
    seed = int(datetime.utcnow().strftime('%Y%m%d%H'))
    random.seed(seed)

    weather = {
        'condition': random.choice(conditions),
        'temperature': round(random.uniform(15, 45), 1),
        'humidity': random.randint(30, 95),
        'wind_speed': round(random.uniform(0, 60), 1),
        'visibility': round(random.uniform(2, 15), 1),
        'description': '',
        'icon': '',
        'location': f'{latitude:.4f}, {longitude:.4f}',
        'updated_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
    }

    # Set description and icon based on condition
    desc_map = {
        'Clear': ('Clear skies, good visibility', 'fa-sun'),
        'Cloudy': ('Overcast skies', 'fa-cloud'),
        'Rainy': ('Heavy rainfall expected', 'fa-cloud-rain'),
        'Stormy': ('Severe storm warning', 'fa-bolt'),
        'Foggy': ('Dense fog, reduced visibility', 'fa-smog'),
        'Extreme Heat': ('Heat wave advisory', 'fa-temperature-high'),
    }
    weather['description'], weather['icon'] = desc_map.get(
        weather['condition'], ('Unknown', 'fa-question')
    )

    random.seed()  # Reset seed
    return weather


# ═══════════════════════════════════════════════
#  NEWS SIMULATION
# ═══════════════════════════════════════════════

def get_simulated_news():
    """
    Generate simulated disaster news feed.
    No external API - fully local simulation.
    """
    news_templates = [
        {
            'title': 'Heavy Rainfall Alert Issued for Delhi-NCR Region',
            'summary': 'IMD has issued a heavy rainfall warning for the next 48 hours. Residents advised to stay indoors.',
            'category': 'Weather',
            'source': 'IMD Alert',
            'time': '2 hours ago',
            'severity': 'warning'
        },
        {
            'title': 'NDRF Teams Deployed in Flood-Affected Areas',
            'summary': 'Multiple NDRF battalions have been deployed across flood-affected districts for rescue operations.',
            'category': 'Rescue',
            'source': 'NDRF Update',
            'time': '4 hours ago',
            'severity': 'info'
        },
        {
            'title': 'Earthquake Preparedness Drill Scheduled',
            'summary': 'A city-wide earthquake preparedness drill will be conducted next week. All citizens are encouraged to participate.',
            'category': 'Preparedness',
            'source': 'District Admin',
            'time': '6 hours ago',
            'severity': 'info'
        },
        {
            'title': 'Fire Safety Compliance Check in Commercial Areas',
            'summary': 'Fire department conducting safety audits across major commercial complexes this week.',
            'category': 'Safety',
            'source': 'Fire Dept',
            'time': '8 hours ago',
            'severity': 'info'
        },
        {
            'title': 'Road Accident Statistics Show 15% Decline',
            'summary': 'Enhanced patrol and quick response times have contributed to reduced road accident fatalities.',
            'category': 'Statistics',
            'source': 'Traffic Police',
            'time': '12 hours ago',
            'severity': 'success'
        },
        {
            'title': 'New Relief Camps Established in Vulnerable Areas',
            'summary': 'District administration has set up 5 new relief camps with capacity for 2000 people.',
            'category': 'Relief',
            'source': 'District Admin',
            'time': '1 day ago',
            'severity': 'info'
        },
    ]
    return news_templates


# ═══════════════════════════════════════════════
#  DISASTER SIMULATION
# ═══════════════════════════════════════════════

def generate_simulated_disaster():
    """
    Generate a simulated disaster event for testing.
    Returns a dict with incident parameters.
    """
    disaster_types = [
        {
            'type': 'Earthquake',
            'descriptions': [
                'Major earthquake measuring 6.2 on Richter scale reported',
                'Moderate tremors felt across the region, buildings shaking',
                'Earthquake aftershock detected, structural damage reported'
            ],
            'victims_range': (5, 50),
            'severity_range': (7, 10),
        },
        {
            'type': 'Flood',
            'descriptions': [
                'Flash flood warning - water levels rising rapidly',
                'Severe waterlogging in residential areas, people stranded',
                'Dam overflow causing flooding in downstream villages'
            ],
            'victims_range': (10, 100),
            'severity_range': (6, 9),
        },
        {
            'type': 'Fire',
            'descriptions': [
                'Major fire erupted in commercial building',
                'Industrial fire spreading to adjacent structures',
                'Residential complex fire, multiple floors affected'
            ],
            'victims_range': (3, 30),
            'severity_range': (6, 10),
        },
        {
            'type': 'Building Collapse',
            'descriptions': [
                'Multi-story building collapsed after foundation failure',
                'Under-construction building collapsed, workers trapped',
                'Old residential building partially collapsed'
            ],
            'victims_range': (5, 40),
            'severity_range': (8, 10),
        },
        {
            'type': 'Cyclone',
            'descriptions': [
                'Severe cyclonic storm approaching coastline',
                'Cyclone making landfall, widespread destruction expected',
                'Post-cyclone relief operations underway'
            ],
            'victims_range': (20, 200),
            'severity_range': (8, 10),
        },
    ]

    disaster = random.choice(disaster_types)

    # Random location around Delhi
    base_lat, base_lon = 28.6139, 77.2090
    lat = base_lat + random.uniform(-0.1, 0.1)
    lon = base_lon + random.uniform(-0.1, 0.1)

    return {
        'emergency_type': disaster['type'],
        'description': random.choice(disaster['descriptions']),
        'latitude': round(lat, 6),
        'longitude': round(lon, 6),
        'num_victims': random.randint(*disaster['victims_range']),
        'severity': random.randint(*disaster['severity_range']),
        'weather': random.choice(['Clear', 'Rainy', 'Stormy']),
    }


# ═══════════════════════════════════════════════
#  HELPER UTILITIES
# ═══════════════════════════════════════════════

def format_datetime(dt_string):
    """Format a datetime string for display."""
    if not dt_string:
        return 'N/A'
    try:
        dt = datetime.strptime(dt_string, '%Y-%m-%d %H:%M:%S')
        return dt.strftime('%d %b %Y, %I:%M %p')
    except (ValueError, TypeError):
        return dt_string


def time_ago(dt_string):
    """Convert a datetime string to a relative time string (e.g., '5 min ago')."""
    if not dt_string:
        return 'N/A'
    try:
        dt = datetime.strptime(dt_string, '%Y-%m-%d %H:%M:%S')
        diff = datetime.utcnow() - dt
        seconds = diff.total_seconds()

        if seconds < 60:
            return 'Just now'
        elif seconds < 3600:
            return f'{int(seconds // 60)} min ago'
        elif seconds < 86400:
            return f'{int(seconds // 3600)} hr ago'
        else:
            return f'{int(seconds // 86400)} days ago'
    except (ValueError, TypeError):
        return dt_string


def get_status_color(status):
    """Return a CSS color class for a given incident status."""
    status_colors = {
        'Pending': 'warning',
        'Assigned': 'info',
        'Accepted': 'primary',
        'On The Way': 'primary',
        'Reached': 'success',
        'Rescue Completed': 'success',
        'Cancelled': 'secondary',
    }
    return status_colors.get(status, 'secondary')


def get_priority_color(priority):
    """Return a CSS color class for a given priority level."""
    priority_colors = {
        'Critical': 'danger',
        'High': 'warning',
        'Medium': 'info',
        'Low': 'success',
    }
    return priority_colors.get(priority, 'secondary')


def allowed_file(filename):
    """Check if an uploaded file has an allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

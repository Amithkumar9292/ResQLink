# ResQLink — Multi Agency Disaster Coordination System

> A complete software-based multi-agency disaster coordination platform built with Python Flask. Zero hardware dependencies — all sensors, GPS, communications, and AI are simulated in software.

---

## 🚀 Quick Start

```bash
# 1. Navigate to the project directory
cd ResQLink

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python app.py

# 4. Open in browser
# http://localhost:5000
```

---

## 🔐 Default Login Credentials

| Role | Username | Password |
|------|----------|----------|
| Citizen | `citizen1` | `citizen123` |
| Police | `police1` | `police123` |
| Fire Department | `fire1` | `fire123` |
| Hospital | `hospital1` | `hospital123` |
| NDRF | `ndrf1` | `ndrf123` |
| District Admin | `district1` | `district123` |
| Administrator | `admin` | `admin123` |

---

## 📁 Project Structure

```
ResQLink/
├── app.py                  # Flask application entry point
├── config.py               # Configuration (dev/prod)
├── database.py             # SQLite database initialization & seeding
├── models.py               # Data access layer (CRUD operations)
├── utils.py                # AI scoring, reports, QR, notifications
├── requirements.txt        # Python dependencies
├── routes/
│   ├── __init__.py          # Blueprint registration
│   ├── auth.py              # Login / Logout / Register
│   ├── citizen.py           # TAB 1 — Citizen Portal
│   ├── responder.py         # TAB 2 — Agency Response Center
│   ├── admin.py             # TAB 3 — Admin Dashboard
│   └── api.py               # REST API endpoints
├── static/
│   ├── css/style.css        # Dark futuristic theme
│   └── js/
│       ├── main.js          # Core logic, theme, notifications
│       ├── map.js           # Leaflet map module
│       ├── charts.js        # Chart.js configurations
│       ├── citizen.js       # Citizen portal logic
│       ├── responder.js     # Responder logic
│       └── dashboard.js     # Admin dashboard logic
├── templates/
│   ├── base.html            # Base layout with navbar
│   ├── index.html           # Landing page
│   ├── login.html           # Login / Register
│   ├── citizen.html         # Citizen Portal (TAB 1)
│   ├── responder.html       # Response Center (TAB 2)
│   ├── dashboard.html       # Admin Dashboard (TAB 3)
│   └── about.html           # About page
├── database/
│   └── resqlink.db          # SQLite database (auto-created)
└── README.md
```

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, Flask |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5 |
| Database | SQLite |
| Maps | Leaflet.js + OpenStreetMap |
| Charts | Chart.js |
| Icons | Font Awesome 6 |
| Reports | ReportLab (PDF), OpenPyXL (Excel), CSV |
| QR Codes | qrcode + Pillow |

---

## 📋 Three Main Tabs

### TAB 1 — Citizen Portal
- Emergency SOS with 8 emergency types
- Browser geolocation (live location)
- Photo upload (optional)
- AI priority scoring
- Request status tracking
- Nearby relief centers
- Emergency helpline numbers
- Citizen history

### TAB 2 — Agency Response Center
- View all emergency requests
- Priority and status filters
- Accept mission → On The Way → Reached → Rescue Completed
- Assign incidents to agencies
- Update resources (ambulance, fire trucks, police vehicles, rescue teams, medical kits)
- Generate daily PDF report
- Offline mode simulation

### TAB 3 — Admin Dashboard
- Live disaster map (Leaflet)
- Statistics cards (total, pending, resolved, critical, avg response time)
- Charts: category distribution, incident timeline, agency performance, resource consumption
- Agency performance table
- Weather & news widgets (simulated)
- User management (CRUD)
- Agency management (CRUD)
- Resource management
- Activity logs
- Export: PDF, CSV, Excel
- Disaster simulation button

---

## 🤖 AI Module (Local — No External API)

Priority score formula:
```
Score = (type_weight × 0.30) + (victim_score × 0.25) +
        (severity × 0.20) + (time_decay × 0.15) +
        (weather × 0.10)
```

Classification:
| Score | Level |
|-------|-------|
| 80–100 | 🔴 Critical |
| 60–79 | 🟠 High |
| 40–59 | 🔵 Medium |
| 0–39 | 🟢 Low |

---

## 📡 Offline Mode

- `navigator.onLine` detects connectivity
- Pending SOS requests stored in `localStorage`
- Auto-sync when connectivity returns
- Offline queue counter + sync progress bar + last sync time

---

## 📊 Database Schema

| Table | Purpose |
|-------|---------|
| users | All 7 roles with session auth |
| agencies | Police, Fire, Hospital, NDRF locations |
| incidents | Emergency reports with priority scoring |
| resources | Ambulances, fire trucks, rescue teams |
| assignments | Incident-to-responder mapping |
| notifications | In-app notification center |
| activity_logs | Audit trail |
| emergency_history | Incident timeline |
| relief_centers | Shelters, camps, safe zones |
| helpline_numbers | Emergency contact directory |

---

## 📝 License

This project is for educational purposes.

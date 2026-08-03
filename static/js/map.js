/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Map Module (Leaflet.js + OpenStreetMap)
 *  Handles all map rendering, markers, popups, and routing.
 * ══════════════════════════════════════════════════
 */

// ── Map Instances ──────────────────────────────────
let resqMap = null;
let markerLayers = {
    incidents: null,
    agencies: null,
    relief: null,
    citizen: null
};

// ── Custom Marker Icons ────────────────────────────
const markerIcons = {
    citizen: createIcon('🆘', '#ff4444'),
    fire_incident: createIcon('🔥', '#ff6b35'),
    flood_incident: createIcon('🌊', '#00b4d8'),
    earthquake_incident: createIcon('⚡', '#ffd93d'),
    accident_incident: createIcon('🚗', '#ff4444'),
    medical_incident: createIcon('🏥', '#00c853'),
    collapse_incident: createIcon('🏚️', '#a855f7'),
    landslide_incident: createIcon('⛰️', '#795548'),
    cyclone_incident: createIcon('🌀', '#2196f3'),
    default_incident: createIcon('🚨', '#ff4444'),
    police: createIcon('🚔', '#2196f3'),
    fire_station: createIcon('🚒', '#ff6b35'),
    hospital: createIcon('🏥', '#00c853'),
    ndrf: createIcon('🛡️', '#ff9800'),
    relief_camp: createIcon('⛺', '#9c27b0'),
    shelter: createIcon('🏠', '#607d8b'),
    safe_zone: createIcon('✅', '#4caf50'),
};

function createIcon(emoji, bgColor) {
    return L.divIcon({
        html: `<div style="
            background:${bgColor};
            width:36px;height:36px;border-radius:50%;
            display:flex;align-items:center;justify-content:center;
            font-size:18px;border:3px solid #fff;
            box-shadow:0 2px 8px rgba(0,0,0,0.4);
            cursor:pointer;
        ">${emoji}</div>`,
        className: 'custom-marker',
        iconSize: [36, 36],
        iconAnchor: [18, 18],
        popupAnchor: [0, -20]
    });
}

// ── Initialize Map ─────────────────────────────────
function initMap(elementId, lat = 28.6139, lng = 77.2090, zoom = 12) {
    if (resqMap) {
        resqMap.remove();
    }

    const mapElement = document.getElementById(elementId);
    if (!mapElement) return null;

    resqMap = L.map(elementId, {
        center: [lat, lng],
        zoom: zoom,
        zoomControl: true,
        attributionControl: true
    });

    // Dark map tile layer
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(resqMap);

    // Initialize layer groups
    markerLayers.incidents = L.layerGroup().addTo(resqMap);
    markerLayers.agencies = L.layerGroup().addTo(resqMap);
    markerLayers.relief = L.layerGroup().addTo(resqMap);
    markerLayers.citizen = L.layerGroup().addTo(resqMap);

    return resqMap;
}

// ── Load Map Data from API ─────────────────────────
function loadMapData() {
    fetch('/api/map/data')
        .then(res => res.json())
        .then(data => {
            clearAllMarkers();
            addIncidentMarkers(data.incidents);
            addAgencyMarkers(data.agencies);
            addReliefMarkers(data.relief_centers);
        })
        .catch(err => console.error('Failed to load map data:', err));
}

// ── Clear All Markers ──────────────────────────────
function clearAllMarkers() {
    Object.values(markerLayers).forEach(layer => {
        if (layer) layer.clearLayers();
    });
}

// ── Add Incident Markers ───────────────────────────
function addIncidentMarkers(incidents) {
    if (!markerLayers.incidents) return;

    incidents.forEach(inc => {
        const iconKey = getIncidentIconKey(inc.emergency_type);
        const icon = markerIcons[iconKey] || markerIcons.default_incident;

        const marker = L.marker([inc.latitude, inc.longitude], { icon: icon });
        marker.bindPopup(createIncidentPopup(inc));
        markerLayers.incidents.addLayer(marker);
    });
}

function getIncidentIconKey(type) {
    const map = {
        'Fire': 'fire_incident',
        'Flood': 'flood_incident',
        'Earthquake': 'earthquake_incident',
        'Road Accident': 'accident_incident',
        'Medical Emergency': 'medical_incident',
        'Building Collapse': 'collapse_incident',
        'Landslide': 'landslide_incident',
        'Cyclone': 'cyclone_incident'
    };
    return map[type] || 'default_incident';
}

function createIncidentPopup(inc) {
    const priorityColors = { 'Critical': '#ff4444', 'High': '#ff6b35', 'Medium': '#00d4ff', 'Low': '#00c853' };
    const color = priorityColors[inc.priority] || '#00d4ff';
    return `
        <div style="min-width:220px;font-family:var(--font-primary);">
            <div style="font-weight:700;font-size:14px;margin-bottom:6px;color:${color};">
                🚨 ${inc.emergency_type}
            </div>
            <div style="font-size:12px;margin-bottom:4px;">
                <strong>Status:</strong> ${inc.status}
            </div>
            <div style="font-size:12px;margin-bottom:4px;">
                <strong>Priority:</strong>
                <span style="color:${color};font-weight:600;">${inc.priority}</span>
            </div>
            <div style="font-size:12px;margin-bottom:4px;">
                <strong>Reported by:</strong> ${inc.citizen_name || 'Unknown'}
            </div>
            <div style="font-size:11px;color:#888;margin-bottom:6px;">
                ${inc.address || `${inc.latitude.toFixed(4)}, ${inc.longitude.toFixed(4)}`}
            </div>
            <div style="font-size:11px;color:#aaa;">
                ${inc.created_at || ''}
            </div>
            <button onclick="viewIncident(${inc.id})"
                style="margin-top:8px;background:#00d4ff;color:#fff;border:none;padding:4px 12px;
                       border-radius:4px;font-size:12px;cursor:pointer;width:100%;">
                View Details
            </button>
        </div>
    `;
}

// ── Add Agency Markers ─────────────────────────────
function addAgencyMarkers(agencies) {
    if (!markerLayers.agencies) return;

    agencies.forEach(ag => {
        const iconKey = getAgencyIconKey(ag.agency_type);
        const icon = markerIcons[iconKey] || markerIcons.police;

        const marker = L.marker([ag.latitude, ag.longitude], { icon: icon });
        marker.bindPopup(`
            <div style="min-width:180px;">
                <div style="font-weight:700;font-size:14px;margin-bottom:4px;color:#00d4ff;">
                    ${ag.name}
                </div>
                <div style="font-size:12px;color:#aaa;">${ag.agency_type}</div>
                <div style="font-size:12px;margin-top:4px;">${ag.address || ''}</div>
                <div style="font-size:12px;margin-top:2px;">📞 ${ag.phone || 'N/A'}</div>
            </div>
        `);
        markerLayers.agencies.addLayer(marker);
    });
}

function getAgencyIconKey(type) {
    const map = {
        'Police': 'police',
        'Fire Department': 'fire_station',
        'Hospital': 'hospital',
        'NDRF': 'ndrf'
    };
    return map[type] || 'police';
}

// ── Add Relief Center Markers ──────────────────────
function addReliefMarkers(centers) {
    if (!markerLayers.relief) return;

    centers.forEach(c => {
        const iconKey = getReliefIconKey(c.center_type);
        const icon = markerIcons[iconKey] || markerIcons.relief_camp;
        const occupancyPct = c.capacity > 0 ? Math.round((c.current_occupancy / c.capacity) * 100) : 0;

        const marker = L.marker([c.latitude, c.longitude], { icon: icon });
        marker.bindPopup(`
            <div style="min-width:180px;">
                <div style="font-weight:700;font-size:14px;margin-bottom:4px;color:#a855f7;">
                    ${c.name}
                </div>
                <div style="font-size:12px;color:#aaa;">${c.center_type}</div>
                <div style="font-size:12px;margin-top:4px;">
                    Capacity: ${c.current_occupancy}/${c.capacity} (${occupancyPct}%)
                </div>
                <div style="background:#1a1f3a;border-radius:4px;height:6px;margin-top:4px;">
                    <div style="background:${occupancyPct > 80 ? '#ff4444' : '#00c853'};height:100%;
                                width:${occupancyPct}%;border-radius:4px;"></div>
                </div>
            </div>
        `);
        markerLayers.relief.addLayer(marker);
    });
}

function getReliefIconKey(type) {
    const map = {
        'Relief Camp': 'relief_camp',
        'Shelter': 'shelter',
        'Safe Zone': 'safe_zone'
    };
    return map[type] || 'relief_camp';
}

// ── Add Citizen Location Marker ────────────────────
function addCitizenMarker(lat, lng) {
    if (!markerLayers.citizen) return;
    markerLayers.citizen.clearLayers();

    const marker = L.marker([lat, lng], { icon: markerIcons.citizen });
    marker.bindPopup(`
        <div style="text-align:center;">
            <div style="font-weight:700;color:#ff4444;font-size:14px;">📍 Your Location</div>
            <div style="font-size:12px;color:#aaa;margin-top:4px;">
                ${lat.toFixed(6)}, ${lng.toFixed(6)}
            </div>
        </div>
    `).openPopup();
    markerLayers.citizen.addLayer(marker);

    if (resqMap) {
        resqMap.setView([lat, lng], 15);
    }
}

// ── Draw Route Between Points ──────────────────────
let currentRoute = null;

function drawRoute(fromLat, fromLng, toLat, toLng) {
    if (currentRoute && resqMap) {
        resqMap.removeLayer(currentRoute);
    }

    // Simple straight-line route visualization
    currentRoute = L.polyline(
        [[fromLat, fromLng], [toLat, toLng]],
        {
            color: '#00d4ff',
            weight: 3,
            opacity: 0.8,
            dashArray: '10, 10',
            className: 'route-line'
        }
    ).addTo(resqMap);

    // Fit bounds to show both points
    resqMap.fitBounds(currentRoute.getBounds().pad(0.3));
}

// ── Get User Location ──────────────────────────────
function getUserLocation(callback) {
    if (!navigator.geolocation) {
        showToast('Geolocation is not supported by your browser', 'warning');
        // Default to Delhi
        callback(28.6139, 77.2090);
        return;
    }

    navigator.geolocation.getCurrentPosition(
        (position) => {
            callback(position.coords.latitude, position.coords.longitude);
        },
        (error) => {
            console.warn('Geolocation error:', error.message);
            showToast('Location access denied. Using default location.', 'warning');
            // Default to Delhi
            callback(28.6139, 77.2090);
        },
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 300000 }
    );
}

// ── Toggle Map Layers ──────────────────────────────
function toggleMapLayer(layerName, visible) {
    const layer = markerLayers[layerName];
    if (!layer || !resqMap) return;

    if (visible) {
        resqMap.addLayer(layer);
    } else {
        resqMap.removeLayer(layer);
    }
}

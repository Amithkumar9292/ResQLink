/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Citizen Portal JavaScript
 *  SOS form handling, geolocation, photo upload,
 *  status polling, and emergency history.
 * ══════════════════════════════════════════════════
 */

document.addEventListener('DOMContentLoaded', () => {
    initCitizenMap();
    initSOSForm();
    initPhotoUpload();
    initEmergencyTypeSelector();
    loadCitizenHistory();
});

// ── Citizen Location ───────────────────────────────
let citizenLat = 28.6139;
let citizenLng = 77.2090;

function initCitizenMap() {
    const mapEl = document.getElementById('citizen-map');
    if (!mapEl) return;

    const map = initMap('citizen-map', citizenLat, citizenLng, 13);

    // Get real browser location
    getUserLocation((lat, lng) => {
        citizenLat = lat;
        citizenLng = lng;
        document.getElementById('sos-latitude').value = lat;
        document.getElementById('sos-longitude').value = lng;
        addCitizenMarker(lat, lng);

        // Reverse geocode for address
        reverseGeocode(lat, lng);
    });

    // Also load nearby agencies and relief centers
    loadMapData();
}

function reverseGeocode(lat, lng) {
    // Use Nominatim for reverse geocoding (free, no API key)
    fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&zoom=16`)
        .then(res => res.json())
        .then(data => {
            if (data.display_name) {
                const addressField = document.getElementById('sos-address');
                if (addressField) addressField.value = data.display_name;
            }
        })
        .catch(() => {
            // Silently fail — address is optional
        });
}

function refreshLocation() {
    const btn = event.target.closest('button');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i> Locating...';
    }

    getUserLocation((lat, lng) => {
        citizenLat = lat;
        citizenLng = lng;
        document.getElementById('sos-latitude').value = lat;
        document.getElementById('sos-longitude').value = lng;
        addCitizenMarker(lat, lng);
        reverseGeocode(lat, lng);
        showToast('Location updated successfully!', 'success');

        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-crosshairs me-1"></i> Refresh Location';
        }
    });
}

// ── Emergency Type Selector ────────────────────────
function initEmergencyTypeSelector() {
    const cards = document.querySelectorAll('.emergency-type-card');
    const hiddenInput = document.getElementById('sos-emergency-type');

    cards.forEach(card => {
        card.addEventListener('click', () => {
            cards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            if (hiddenInput) hiddenInput.value = card.dataset.type;
        });
    });
}

// ── Photo Upload ───────────────────────────────────
function initPhotoUpload() {
    const uploadArea = document.getElementById('photo-upload-area');
    const fileInput = document.getElementById('sos-photo');
    const preview = document.getElementById('photo-preview');

    if (!uploadArea || !fileInput) return;

    uploadArea.addEventListener('click', () => fileInput.click());

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = 'var(--accent-blue)';
        uploadArea.style.background = 'rgba(0, 212, 255, 0.05)';
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.style.borderColor = '';
        uploadArea.style.background = '';
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = '';
        uploadArea.style.background = '';
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            handlePhotoPreview(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handlePhotoPreview(e.target.files[0]);
        }
    });
}

function handlePhotoPreview(file) {
    const preview = document.getElementById('photo-preview');
    const uploadText = document.getElementById('upload-text');
    if (!preview) return;

    if (!file.type.startsWith('image/')) {
        showToast('Please select an image file', 'warning');
        return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
        preview.src = e.target.result;
        preview.style.display = 'block';
        if (uploadText) uploadText.style.display = 'none';
    };
    reader.readAsDataURL(file);
}

// ── SOS Form Submission ────────────────────────────
function initSOSForm() {
    const form = document.getElementById('sos-form');
    if (!form) return;

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        submitSOS(form);
    });
}

function submitSOS(form) {
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    // Validate emergency type
    const emergencyType = document.getElementById('sos-emergency-type').value;
    if (!emergencyType) {
        showToast('Please select an emergency type', 'warning');
        return;
    }

    // Check if offline
    if (!navigator.onLine) {
        const formData = {
            emergency_type: emergencyType,
            description: document.getElementById('sos-description').value,
            latitude: citizenLat,
            longitude: citizenLng,
            address: document.getElementById('sos-address').value,
            num_victims: parseInt(document.getElementById('sos-victims').value) || 1,
            severity: parseInt(document.getElementById('sos-severity').value) || 5,
        };
        addToOfflineQueue(formData);
        resetSOSForm();
        return;
    }

    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Sending SOS...';

    const formData = new FormData(form);
    formData.set('latitude', citizenLat);
    formData.set('longitude', citizenLng);

    fetch('/citizen/sos', {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast(`SOS Submitted! Incident #${data.incident_id} — Priority: ${data.priority_level}`, 'success');
            if (data.assigned_agency) {
                showToast(`Assigned to: ${data.assigned_agency}`, 'info');
            }
            resetSOSForm();
            loadCitizenHistory();
            loadMapData();
        } else {
            showToast('Failed to submit SOS. Please try again.', 'danger');
        }
    })
    .catch(() => {
        showToast('Network error. Request saved to offline queue.', 'warning');
        const formObj = {
            emergency_type: emergencyType,
            description: document.getElementById('sos-description').value,
            latitude: citizenLat,
            longitude: citizenLng,
            address: document.getElementById('sos-address').value,
            num_victims: parseInt(document.getElementById('sos-victims').value) || 1,
            severity: parseInt(document.getElementById('sos-severity').value) || 5,
        };
        addToOfflineQueue(formObj);
        resetSOSForm();
    })
    .finally(() => {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
    });
}

function resetSOSForm() {
    const form = document.getElementById('sos-form');
    if (form) form.reset();

    document.querySelectorAll('.emergency-type-card').forEach(c => c.classList.remove('selected'));
    const preview = document.getElementById('photo-preview');
    if (preview) preview.style.display = 'none';
    const uploadText = document.getElementById('upload-text');
    if (uploadText) uploadText.style.display = 'block';

    document.getElementById('sos-latitude').value = citizenLat;
    document.getElementById('sos-longitude').value = citizenLng;
}

// ── Citizen History ────────────────────────────────
function loadCitizenHistory(page = 1) {
    fetch(`/citizen/history?page=${page}`)
        .then(res => res.json())
        .then(data => {
            renderCitizenHistory(data.incidents, data.page, data.pages);
        })
        .catch(() => {});
}

function renderCitizenHistory(incidents, currentPage, totalPages) {
    const container = document.getElementById('citizen-history-list');
    if (!container) return;

    if (!incidents || incidents.length === 0) {
        container.innerHTML = `
            <div class="text-center py-4">
                <i class="fas fa-history" style="font-size:3rem;color:var(--text-muted);"></i>
                <p class="mt-2" style="color:var(--text-muted);">No emergency history yet</p>
            </div>`;
        return;
    }

    const priorityColors = { 'Critical': 'red', 'High': 'orange', 'Medium': 'blue', 'Low': 'green' };
    const statusIcons = {
        'Pending': 'fa-clock text-yellow',
        'Assigned': 'fa-user-check text-accent',
        'Accepted': 'fa-handshake text-accent',
        'On The Way': 'fa-truck text-orange',
        'Reached': 'fa-map-pin text-green',
        'Rescue Completed': 'fa-check-circle text-green',
    };

    container.innerHTML = incidents.map(inc => `
        <div class="incident-card animate-card" onclick="viewIncident(${inc.id})" style="cursor:pointer;">
            <div class="incident-priority-bar priority-bar-${(inc.priority_level || 'medium').toLowerCase()}"></div>
            <div class="d-flex justify-content-between align-items-start ps-3">
                <div>
                    <div class="d-flex align-items-center gap-2 mb-1">
                        <strong style="font-size:0.95rem;">#${inc.id} — ${inc.emergency_type}</strong>
                        <span class="badge badge-resq badge-${(inc.priority_level || 'medium').toLowerCase()}">${inc.priority_level}</span>
                    </div>
                    <p class="mb-1" style="font-size:0.85rem;color:var(--text-secondary);">
                        ${escapeHtml((inc.description || '').substring(0, 100))}${(inc.description || '').length > 100 ? '...' : ''}
                    </p>
                    <small class="text-muted-resq">
                        <i class="fas fa-clock me-1"></i>${timeAgo(inc.created_at)}
                        <span class="ms-2"><i class="fas fa-map-marker-alt me-1"></i>${inc.address || 'Location recorded'}</span>
                    </small>
                </div>
                <div class="text-end">
                    <i class="fas ${statusIcons[inc.status] || 'fa-question-circle text-muted-resq'}" style="font-size:1.2rem;"></i>
                    <div style="font-size:0.75rem;color:var(--text-muted);margin-top:4px;">${inc.status}</div>
                </div>
            </div>
        </div>
    `).join('');

    // Pagination
    if (totalPages > 1) {
        let pagHtml = '<nav class="mt-3"><ul class="pagination pagination-resq justify-content-center">';
        for (let i = 1; i <= totalPages; i++) {
            pagHtml += `<li class="page-item ${i === currentPage ? 'active' : ''}">
                <a class="page-link" href="#" onclick="loadCitizenHistory(${i});return false;">${i}</a>
            </li>`;
        }
        pagHtml += '</ul></nav>';
        container.innerHTML += pagHtml;

        for( )
    }
}

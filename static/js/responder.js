/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Responder JavaScript
 *  Mission workflow, resource updates, offline sim,
 *  and daily report generation.
 * ══════════════════════════════════════════════════
 */

document.addEventListener('DOMContentLoaded', () => {
    initResponderMap();
    initMissionControls();
    initResourceForms();
    initOfflineSimulation();
    initResponderFilters();
});

// ── Responder Map ──────────────────────────────────
function initResponderMap() {
    const mapEl = document.getElementById('responder-map');
    if (!mapEl) return;

    initMap('responder-map', 28.6139, 77.2090, 12);
    loadMapData();
}

// ── Mission Workflow Controls ──────────────────────
function initMissionControls() {
    // Delegated event listeners for dynamic incident cards
    document.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-action]');
        if (!btn) return;

        const action = btn.dataset.action;
        const incidentId = btn.dataset.incidentId;

        switch (action) {
            case 'accept':
                acceptMission(incidentId, btn);
                break;
            case 'status-update':
                updateMissionStatus(incidentId, btn.dataset.status, btn);
                break;
            case 'assign':
                showAssignModal(incidentId);
                break;
            case 'view-timeline':
                loadTimeline(incidentId);
                break;
        }
    });
}

function acceptMission(incidentId, btn) {
    if (!confirm('Accept this mission?')) return;

    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';

    fetch(`/responder/accept/${incidentId}`, {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast(data.message, 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.message || 'Failed to accept', 'danger');
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-check me-1"></i>Accept';
        }
    })
    .catch(() => {
        showToast('Network error', 'danger');
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-check me-1"></i>Accept';
    });
}

function updateMissionStatus(incidentId, status, btn) {
    const statusLabels = {
        'On The Way': 'mark as En Route',
        'Reached': 'mark as Arrived',
        'Rescue Completed': 'complete rescue'
    };
    if (!confirm(`Are you sure you want to ${statusLabels[status] || status}?`)) return;

    btn.disabled = true;
    const origHtml = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';

    const formData = new FormData();
    formData.set('status', status);

    // Check for notes
    const notesInput = document.getElementById(`notes-${incidentId}`);
    if (notesInput) formData.set('notes', notesInput.value);

    fetch(`/responder/status/${incidentId}`, {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast(data.message, 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.message || 'Failed to update', 'danger');
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    })
    .catch(() => {
        showToast('Network error', 'danger');
        btn.disabled = false;
        btn.innerHTML = origHtml;
    });
}

function showAssignModal(incidentId) {
    const modal = document.getElementById('assignModal');
    if (!modal) return;
    document.getElementById('assign-incident-id').value = incidentId;
    new bootstrap.Modal(modal).show();
}

function submitAssignment() {
    const incidentId = document.getElementById('assign-incident-id').value;
    const agencyId = document.getElementById('assign-agency-select').value;

    if (!agencyId) {
        showToast('Please select an agency', 'warning');
        return;
    }

    const formData = new FormData();
    formData.set('agency_id', agencyId);

    fetch(`/responder/assign/${incidentId}`, {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast(data.message, 'success');
            bootstrap.Modal.getInstance(document.getElementById('assignModal')).hide();
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.message || 'Assignment failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

// ── Timeline ───────────────────────────────────────
function loadTimeline(incidentId) {
    fetch(`/responder/timeline/${incidentId}`)
        .then(res => res.json())
        .then(data => {
            showTimelineModal(incidentId, data.timeline);
        })
        .catch(() => showToast('Failed to load timeline', 'danger'));
}

function showTimelineModal(incidentId, timeline) {
    let modal = document.getElementById('timelineModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'timelineModal';
        modal.className = 'modal fade';
        modal.tabIndex = -1;
        modal.innerHTML = `
            <div class="modal-dialog">
                <div class="modal-content modal-content-resq">
                    <div class="modal-header modal-header-resq">
                        <h5 class="modal-title"><i class="fas fa-clock text-accent me-2"></i>Emergency Timeline</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body modal-body-resq" id="timelineModalBody"></div>
                </div>
            </div>`;
        document.body.appendChild(modal);
    }

    const body = document.getElementById('timelineModalBody');
    if (!timeline || timeline.length === 0) {
        body.innerHTML = '<p class="text-muted-resq">No timeline data available</p>';
    } else {
        body.innerHTML = `<div class="timeline">${timeline.map((t, i) => `
            <div class="timeline-item ${i === timeline.length - 1 ? 'active' : 'completed'}">
                <div class="timeline-time">${formatDateTime(t.created_at)}</div>
                <div class="timeline-title">${escapeHtml(t.status)}</div>
                <div class="timeline-desc">${escapeHtml(t.note || '')}</div>
                ${t.updated_by_name ? `<small class="text-muted-resq">by ${escapeHtml(t.updated_by_name)}</small>` : ''}
            </div>
        `).join('')}</div>`;
    }

    new bootstrap.Modal(modal).show();
}

// ── Resource Management ────────────────────────────
function initResourceForms() {
    document.addEventListener('submit', (e) => {
        if (e.target.classList.contains('resource-form')) {
            e.preventDefault();
            updateResource(e.target);
        }
    });
}

function updateResource(form) {
    const formData = new FormData(form);
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';

    fetch('/responder/resources/update', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast('Resource updated!', 'success');
        } else {
            showToast(data.message || 'Update failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'))
    .finally(() => {
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-save me-1"></i>Save';
    });
}

// ── Offline Mode Simulation ────────────────────────
let offlineSimulated = false;

function initOfflineSimulation() {
    const toggle = document.getElementById('offline-toggle');
    if (!toggle) return;

    toggle.addEventListener('change', () => {
        offlineSimulated = toggle.checked;
        const badge = document.getElementById('offline-sim-badge');
        const syncPanel = document.getElementById('offline-sync-panel');

        if (offlineSimulated) {
            if (badge) badge.classList.add('visible');
            if (syncPanel) syncPanel.style.display = 'block';
            showToast('⚡ Offline mode simulated. New requests will be queued.', 'warning');
        } else {
            if (badge) badge.classList.remove('visible');
            if (syncPanel) syncPanel.style.display = 'none';
            showToast('🌐 Back online. Syncing pending requests...', 'success');
            syncOfflineQueue();
        }
    });
}

// ── Filters ────────────────────────────────────────
function initResponderFilters() {
    const filterForm = document.getElementById('responder-filter-form');
    if (!filterForm) return;

    filterForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const params = new URLSearchParams(new FormData(filterForm));
        window.location.href = `/responder/?${params.toString()}`;
    });

    // Quick filter buttons
    document.querySelectorAll('[data-filter-status]').forEach(btn => {
        btn.addEventListener('click', () => {
            window.location.href = `/responder/?status=${btn.dataset.filterStatus}`;
        });
    });

    document.querySelectorAll('[data-filter-priority]').forEach(btn => {
        btn.addEventListener('click', () => {
            window.location.href = `/responder/?priority=${btn.dataset.filterPriority}`;
        });
    });
}

// ── Generate Daily Report ──────────────────────────
function generateDailyReport() {
    showToast('Generating daily report...', 'info');
    window.location.href = '/responder/report/daily';
}

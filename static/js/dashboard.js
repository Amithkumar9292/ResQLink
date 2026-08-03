/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Admin Dashboard JavaScript
 *  Chart rendering, statistics polling, user/agency/
 *  resource CRUD, export, and disaster simulation.
 * ══════════════════════════════════════════════════
 */

document.addEventListener('DOMContentLoaded', () => {
    initDashboardMap();
    refreshAllCharts();
    initDashboardPolling();
    initManagementModals();
    initDisasterSimulation();
});

// ── Dashboard Map ──────────────────────────────────
function initDashboardMap() {
    const mapEl = document.getElementById('dashboard-map');
    if (!mapEl) return;
    initMap('dashboard-map', 28.6139, 77.2090, 12);
    loadMapData();
}

// ── Auto-Refresh Polling ───────────────────────────
function initDashboardPolling() {
    // Refresh stats every 30 seconds
    setInterval(() => {
        refreshDashboardStats();
        loadMapData();
    }, 30000);
}

function refreshDashboardStats() {
    fetch('/api/statistics')
        .then(res => res.json())
        .then(stats => {
            updateStatCard('stat-total', stats.total);
            updateStatCard('stat-pending', stats.pending);
            updateStatCard('stat-active', stats.assigned);
            updateStatCard('stat-resolved', stats.resolved);
            updateStatCard('stat-critical', stats.critical);
            updateStatCard('stat-response', stats.avg_response_time);
        })
        .catch(() => {});
}

function updateStatCard(elementId, value) {
    const el = document.getElementById(elementId);
    if (el) {
        const current = parseInt(el.textContent) || 0;
        if (current !== value) {
            el.textContent = value;
            el.style.animation = 'none';
            el.offsetHeight; // Trigger reflow
            el.style.animation = 'counter-up 0.5s ease-out';
        }
    }
}

// ── Management Modals ──────────────────────────────
function initManagementModals() {
    // User Management
    const userForm = document.getElementById('user-form');
    if (userForm) {
        userForm.addEventListener('submit', (e) => {
            e.preventDefault();
            submitUserForm(userForm);
        });
    }

    // Agency Management
    const agencyForm = document.getElementById('agency-form');
    if (agencyForm) {
        agencyForm.addEventListener('submit', (e) => {
            e.preventDefault();
            submitAgencyForm(agencyForm);
        });
    }
}

// ── User Management CRUD ───────────────────────────
function loadUsers(role = '', search = '') {
    fetch(`/admin/users?role=${role}&search=${encodeURIComponent(search)}`)
        .then(res => res.json())
        .then(data => renderUserTable(data.users))
        .catch(() => showToast('Failed to load users', 'danger'));
}

function renderUserTable(users) {
    const tbody = document.getElementById('user-table-body');
    if (!tbody) return;

    tbody.innerHTML = users.map(u => `
        <tr>
            <td>${u.id}</td>
            <td>
                <strong>${escapeHtml(u.full_name)}</strong><br>
                <small class="text-muted-resq">@${escapeHtml(u.username)}</small>
            </td>
            <td><span class="badge badge-resq" style="background:var(--bg-input);color:var(--text-secondary);">${u.role}</span></td>
            <td>${escapeHtml(u.email || '-')}</td>
            <td>${escapeHtml(u.phone || '-')}</td>
            <td>${u.is_active ? '<span class="text-green">Active</span>' : '<span class="text-red">Inactive</span>'}</td>
            <td>
                <button class="btn btn-sm btn-outline-resq me-1" onclick="editUser(${u.id})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn btn-sm btn-danger-resq" onclick="toggleUserStatus(${u.id}, ${u.is_active})">
                    <i class="fas fa-${u.is_active ? 'ban' : 'check'}"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function submitUserForm(form) {
    const formData = new FormData(form);
    const isEdit = formData.get('user_id');
    const url = isEdit ? `/admin/users/update/${isEdit}` : '/admin/users/create';

    fetch(url, { method: 'POST', body: formData })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showToast(data.message, 'success');
                bootstrap.Modal.getInstance(document.getElementById('userModal')).hide();
                loadUsers();
                form.reset();
            } else {
                showToast(data.message || 'Operation failed', 'danger');
            }
        })
        .catch(() => showToast('Network error', 'danger'));
}

function editUser(userId) {
    fetch(`/admin/users?search=`)
        .then(res => res.json())
        .then(data => {
            const user = data.users.find(u => u.id === userId);
            if (!user) return;

            document.getElementById('user-form-id').value = user.id;
            document.getElementById('user-form-username').value = user.username;
            document.getElementById('user-form-name').value = user.full_name;
            document.getElementById('user-form-email').value = user.email || '';
            document.getElementById('user-form-phone').value = user.phone || '';
            document.getElementById('user-form-role').value = user.role;

            const pwField = document.getElementById('user-form-password');
            if (pwField) pwField.required = false;

            document.getElementById('userModalLabel').textContent = 'Edit User';
            new bootstrap.Modal(document.getElementById('userModal')).show();
        });
}

function toggleUserStatus(userId, currentStatus) {
    const action = currentStatus ? 'deactivate' : 'activate';
    if (!confirm(`Are you sure you want to ${action} this user?`)) return;

    if (currentStatus) {
        fetch(`/admin/users/delete/${userId}`, { method: 'POST' })
            .then(res => res.json())
            .then(data => {
                showToast(data.message, data.success ? 'success' : 'danger');
                loadUsers();
            });
    } else {
        const formData = new FormData();
        formData.set('is_active', '1');
        fetch(`/admin/users/update/${userId}`, { method: 'POST', body: formData })
            .then(res => res.json())
            .then(data => {
                showToast(data.message, data.success ? 'success' : 'danger');
                loadUsers();
            });
    }
}

function showCreateUserModal() {
    const form = document.getElementById('user-form');
    if (form) form.reset();
    document.getElementById('user-form-id').value = '';
    document.getElementById('userModalLabel').textContent = 'Create User';
    const pwField = document.getElementById('user-form-password');
    if (pwField) pwField.required = true;
    new bootstrap.Modal(document.getElementById('userModal')).show();
}

// ── Agency Management ──────────────────────────────
function loadAgencies() {
    fetch('/admin/agencies')
        .then(res => res.json())
        .then(data => renderAgencyTable(data.agencies))
        .catch(() => showToast('Failed to load agencies', 'danger'));
}

function renderAgencyTable(agencies) {
    const tbody = document.getElementById('agency-table-body');
    if (!tbody) return;

    tbody.innerHTML = agencies.map(a => `
        <tr>
            <td>${a.id}</td>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td><span class="badge badge-resq" style="background:var(--bg-input);color:var(--text-secondary);">${a.type}</span></td>
            <td>${escapeHtml(a.address || '-')}</td>
            <td>${escapeHtml(a.phone || '-')}</td>
            <td>${a.is_active ? '<span class="text-green">Active</span>' : '<span class="text-red">Inactive</span>'}</td>
        </tr>
    `).join('');
}

function submitAgencyForm(form) {
    const formData = new FormData(form);
    fetch('/admin/agencies/create', { method: 'POST', body: formData })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showToast(data.message, 'success');
                bootstrap.Modal.getInstance(document.getElementById('agencyModal')).hide();
                loadAgencies();
                form.reset();
            } else {
                showToast(data.message || 'Failed', 'danger');
            }
        })
        .catch(() => showToast('Network error', 'danger'));
}

function showCreateAgencyModal() {
    const form = document.getElementById('agency-form');
    if (form) form.reset();
    new bootstrap.Modal(document.getElementById('agencyModal')).show();
}

// ── Resource Management ────────────────────────────
function loadResources() {
    fetch('/admin/resources')
        .then(res => res.json())
        .then(data => renderResourceTable(data.resources))
        .catch(() => showToast('Failed to load resources', 'danger'));
}

function renderResourceTable(resources) {
    const tbody = document.getElementById('resource-table-body');
    if (!tbody) return;

    tbody.innerHTML = resources.map(r => `
        <tr>
            <td>${escapeHtml(r.agency_name)}</td>
            <td>${escapeHtml(r.resource_type)}</td>
            <td>${escapeHtml(r.name)}</td>
            <td><strong>${r.total}</strong></td>
            <td class="text-green">${r.available}</td>
            <td class="text-orange">${r.in_use}</td>
            <td>
                <div class="progress progress-resq" style="width:100px;">
                    <div class="progress-bar bg-success" style="width:${r.total > 0 ? (r.available / r.total * 100) : 0}%"></div>
                </div>
            </td>
        </tr>
    `).join('');
}

// ── Export Functions ────────────────────────────────
function exportPDF() {
    showToast('Generating PDF report...', 'info');
    window.location.href = '/admin/export/pdf';
}

function exportCSV() {
    showToast('Generating CSV report...', 'info');
    window.location.href = '/admin/export/csv';
}

function exportExcel() {
    showToast('Generating Excel report...', 'info');
    window.location.href = '/admin/export/excel';
}

// ── Disaster Simulation ────────────────────────────
function initDisasterSimulation() {
    const btn = document.getElementById('simulate-disaster-btn');
    if (!btn) return;

    btn.addEventListener('click', simulateDisaster);
}

function simulateDisaster() {
    if (!confirm('This will create a simulated disaster incident. Continue?')) return;

    const btn = document.getElementById('simulate-disaster-btn');
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Simulating...';

    fetch('/admin/simulate', {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            showToast(`🌪️ ${data.message}`, 'warning');
            showToast(`Priority: ${data.priority_level} (${data.priority_score})`, 'info');
            if (data.assigned_agency) {
                showToast(`Assigned to: ${data.assigned_agency}`, 'info');
            }
            // Refresh dashboard
            setTimeout(() => {
                refreshDashboardStats();
                loadMapData();
                refreshAllCharts();
            }, 1000);
        }
    })
    .catch(() => showToast('Simulation failed', 'danger'))
    .finally(() => {
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-bolt me-2"></i>Simulate Disaster';
    });
}

// ── Activity Logs ──────────────────────────────────
function loadActivityLogs() {
    fetch('/admin/logs?limit=50')
        .then(res => res.json())
        .then(data => renderActivityLogs(data.logs))
        .catch(() => {});
}

function renderActivityLogs(logs) {
    const container = document.getElementById('activity-log-list');
    if (!container) return;

    container.innerHTML = logs.map(log => `
        <div class="notification-item">
            <div class="d-flex justify-content-between">
                <span class="notif-title">${escapeHtml(log.action)}</span>
                <span class="notif-time">${timeAgo(log.created_at)}</span>
            </div>
            <div class="notif-message">${escapeHtml(log.details || '')}</div>
            <small class="text-muted-resq">${escapeHtml(log.full_name || 'System')} • ${escapeHtml(log.ip_address || '')}</small>
        </div>
    `).join('');
}

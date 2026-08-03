/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Main JavaScript Module
 *  Core application logic, theme toggle, notifications,
 *  animated counters, page transitions, and search.
 * ══════════════════════════════════════════════════
 */

// ── Loading Screen ─────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    const loader = document.getElementById('loading-screen');
    if (loader) {
        setTimeout(() => {
            loader.classList.add('hidden');
            setTimeout(() => loader.remove(), 500);
        }, 800);
    }

    initThemeToggle();
    initAnimatedCounters();
    initNotifications();
    initSearch();
    initTooltips();
    initFlashMessages();
});

// ── Dark / Light Mode Toggle ───────────────────────
function initThemeToggle() {
    const toggleBtn = document.getElementById('theme-toggle');
    if (!toggleBtn) return;

    const saved = localStorage.getItem('resqlink-theme') || 'dark';
    applyTheme(saved);

    toggleBtn.addEventListener('click', () => {
        const current = document.documentElement.getAttribute('data-theme');
        const next = current === 'light' ? 'dark' : 'light';
        applyTheme(next);
        localStorage.setItem('resqlink-theme', next);
    });
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    const icon = document.querySelector('#theme-toggle i');
    if (icon) {
        icon.className = theme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
    }
}

// ── Animated Counters ──────────────────────────────
function initAnimatedCounters() {
    const counters = document.querySelectorAll('[data-counter]');
    if (!counters.length) return;

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    counters.forEach(el => observer.observe(el));
}

function animateCounter(el) {
    const target = parseInt(el.getAttribute('data-counter'), 10);
    const duration = 1500;
    const start = performance.now();

    function update(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        // Ease-out quad
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target);
        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            el.textContent = target;
        }
    }
    requestAnimationFrame(update);
}

// ── Notification System ────────────────────────────
let notificationInterval = null;

function initNotifications() {
    loadNotifications();
    // Poll every 30 seconds
    notificationInterval = setInterval(loadNotifications, 30000);
}

function loadNotifications() {
    fetch('/api/notifications?limit=10')
        .then(res => res.json())
        .then(data => {
            updateNotificationBadge(data.unread_count);
            renderNotificationDropdown(data.notifications);
        })
        .catch(() => {});
}

function updateNotificationBadge(count) {
    const badges = document.querySelectorAll('.notification-count');
    badges.forEach(badge => {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'inline-block' : 'none';
    });
}

function renderNotificationDropdown(notifications) {
    const container = document.getElementById('notification-list');
    if (!container) return;

    if (!notifications || notifications.length === 0) {
        container.innerHTML = `
            <div class="text-center py-4">
                <i class="fas fa-bell-slash" style="font-size:2rem;color:var(--text-muted);"></i>
                <p class="mt-2" style="color:var(--text-muted);font-size:0.85rem;">No notifications</p>
            </div>`;
        return;
    }

    container.innerHTML = notifications.map(n => `
        <div class="notification-item ${n.is_read ? '' : 'unread'}"
             onclick="markNotificationRead(${n.id})">
            <div class="notif-title">
                <i class="fas ${getNotifIcon(n.type)} me-1" style="color:${getNotifColor(n.type)};"></i>
                ${escapeHtml(n.title)}
            </div>
            <div class="notif-message">${escapeHtml(n.message)}</div>
            <div class="notif-time">${timeAgo(n.created_at)}</div>
        </div>
    `).join('');
}

function getNotifIcon(type) {
    const icons = {
        'info': 'fa-info-circle',
        'warning': 'fa-exclamation-triangle',
        'danger': 'fa-exclamation-circle',
        'success': 'fa-check-circle',
        'email': 'fa-envelope',
        'sms': 'fa-comment-dots'
    };
    return icons[type] || 'fa-bell';
}

function getNotifColor(type) {
    const colors = {
        'info': 'var(--accent-blue)',
        'warning': 'var(--accent-orange)',
        'danger': 'var(--accent-red)',
        'success': 'var(--accent-green)',
        'email': 'var(--accent-purple)',
        'sms': 'var(--accent-cyan)'
    };
    return colors[type] || 'var(--accent-blue)';
}

function markNotificationRead(id) {
    fetch(`/api/notifications/read/${id}`, { method: 'POST' })
        .then(() => loadNotifications())
        .catch(() => {});
}

function markAllNotificationsRead() {
    fetch('/api/notifications/read-all', { method: 'POST' })
        .then(() => loadNotifications())
        .catch(() => {});
}

// ── Search ─────────────────────────────────────────
function initSearch() {
    const searchInput = document.getElementById('global-search');
    if (!searchInput) return;

    let debounceTimer;
    searchInput.addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            const query = e.target.value.trim();
            if (query.length >= 2) {
                performSearch(query);
            } else {
                hideSearchResults();
            }
        }, 300);
    });

    // Close on click outside
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.search-bar')) {
            hideSearchResults();
        }
    });
}

function performSearch(query) {
    fetch(`/api/search?q=${encodeURIComponent(query)}`)
        .then(res => res.json())
        .then(data => showSearchResults(data.results))
        .catch(() => {});
}

function showSearchResults(results) {
    let dropdown = document.getElementById('search-results');
    if (!dropdown) {
        dropdown = document.createElement('div');
        dropdown.id = 'search-results';
        dropdown.style.cssText = `
            position:absolute;top:100%;left:0;right:0;z-index:1060;
            background:var(--bg-card);border:1px solid var(--border-color);
            border-radius:var(--radius-sm);box-shadow:var(--shadow-md);
            max-height:300px;overflow-y:auto;margin-top:5px;
        `;
        document.querySelector('.search-bar').appendChild(dropdown);
    }

    if (!results.length) {
        dropdown.innerHTML = '<div class="p-3 text-center" style="color:var(--text-muted);">No results found</div>';
        return;
    }

    dropdown.innerHTML = results.map(r => `
        <a href="#" onclick="viewIncident(${r.id})" class="d-block px-3 py-2 notification-item">
            <div class="d-flex justify-content-between align-items-center">
                <span class="notif-title">${escapeHtml(r.title)}</span>
                <span class="badge badge-resq badge-${r.priority.toLowerCase()}">${r.priority}</span>
            </div>
            <div class="notif-message">${escapeHtml(r.subtitle)}</div>
        </a>
    `).join('');
}

function hideSearchResults() {
    const dropdown = document.getElementById('search-results');
    if (dropdown) dropdown.remove();
}

// ── Flash Messages ─────────────────────────────────
function initFlashMessages() {
    const flashes = document.querySelectorAll('.alert-dismissible');
    flashes.forEach(alert => {
        setTimeout(() => {
            alert.style.animation = 'slide-in-right 0.3s ease reverse';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
}

// ── Toast Notifications ────────────────────────────
function showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container-resq';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast-resq ${type}`;
    const icons = {
        'success': 'fa-check-circle',
        'danger': 'fa-exclamation-circle',
        'warning': 'fa-exclamation-triangle',
        'info': 'fa-info-circle'
    };
    toast.innerHTML = `
        <i class="fas ${icons[type] || icons.info}" style="font-size:1.2rem;color:var(--accent-${type === 'danger' ? 'red' : type === 'success' ? 'green' : type === 'warning' ? 'orange' : 'blue'});"></i>
        <span style="flex:1;font-size:0.9rem;">${message}</span>
        <i class="fas fa-times" style="cursor:pointer;color:var(--text-muted);" onclick="this.parentElement.remove()"></i>
    `;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(50px)';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ── Tooltips ───────────────────────────────────────
function initTooltips() {
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(el => new bootstrap.Tooltip(el));
}

// ── Utility Functions ──────────────────────────────
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function timeAgo(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString + 'Z');
    const now = new Date();
    const seconds = Math.floor((now - date) / 1000);

    if (seconds < 60) return 'Just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)} hr ago`;
    return `${Math.floor(seconds / 86400)} days ago`;
}

function formatDateTime(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString + 'Z');
    return date.toLocaleString('en-IN', {
        day: '2-digit', month: 'short', year: 'numeric',
        hour: '2-digit', minute: '2-digit', hour12: true
    });
}

function viewIncident(id) {
    fetch(`/api/incidents/${id}`)
        .then(res => res.json())
        .then(data => {
            showIncidentModal(data.incident, data.timeline);
        })
        .catch(() => showToast('Failed to load incident details', 'danger'));
}

function showIncidentModal(incident, timeline) {
    let modal = document.getElementById('incidentDetailModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'incidentDetailModal';
        modal.className = 'modal fade';
        modal.tabIndex = -1;
        modal.innerHTML = `
            <div class="modal-dialog modal-lg modal-dialog-scrollable">
                <div class="modal-content modal-content-resq">
                    <div class="modal-header modal-header-resq">
                        <h5 class="modal-title" id="incidentModalTitle"></h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body modal-body-resq" id="incidentModalBody"></div>
                </div>
            </div>`;
        document.body.appendChild(modal);
    }

    const priorityColors = { 'Critical': 'red', 'High': 'orange', 'Medium': 'blue', 'Low': 'green' };
    const pColor = priorityColors[incident.priority_level] || 'blue';

    document.getElementById('incidentModalTitle').innerHTML =
        `<i class="fas fa-exclamation-triangle text-${pColor} me-2"></i>Incident #${incident.id} - ${incident.emergency_type}`;

    let timelineHtml = '';
    if (timeline && timeline.length) {
        timelineHtml = `<div class="timeline mt-3">` +
            timeline.map((t, i) => `
                <div class="timeline-item ${i === timeline.length - 1 ? 'active' : 'completed'}">
                    <div class="timeline-time">${formatDateTime(t.created_at)}</div>
                    <div class="timeline-title">${escapeHtml(t.status)}</div>
                    <div class="timeline-desc">${escapeHtml(t.note || '')}</div>
                </div>
            `).join('') + '</div>';
    }

    document.getElementById('incidentModalBody').innerHTML = `
        <div class="row g-3">
            <div class="col-md-6">
                <div class="card-resq p-3 mb-3">
                    <h6 class="text-accent mb-2"><i class="fas fa-info-circle me-1"></i> Details</h6>
                    <table class="table table-sm table-resq mb-0">
                        <tr><td class="text-muted-resq">Type</td><td>${incident.emergency_type}</td></tr>
                        <tr><td class="text-muted-resq">Priority</td><td><span class="badge badge-resq badge-${incident.priority_level.toLowerCase()}">${incident.priority_level}</span> (${incident.priority_score})</td></tr>
                        <tr><td class="text-muted-resq">Status</td><td>${incident.status}</td></tr>
                        <tr><td class="text-muted-resq">Victims</td><td>${incident.num_victims}</td></tr>
                        <tr><td class="text-muted-resq">Severity</td><td>${incident.severity}/10</td></tr>
                        <tr><td class="text-muted-resq">Weather</td><td>${incident.weather_condition || 'N/A'}</td></tr>
                        <tr><td class="text-muted-resq">Created</td><td>${formatDateTime(incident.created_at)}</td></tr>
                    </table>
                </div>
                <div class="card-resq p-3">
                    <h6 class="text-accent mb-2"><i class="fas fa-map-marker-alt me-1"></i> Location</h6>
                    <p class="mb-1" style="font-size:0.9rem;">${incident.address || 'N/A'}</p>
                    <small class="text-muted-resq">${incident.latitude}, ${incident.longitude}</small>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card-resq p-3 mb-3">
                    <h6 class="text-accent mb-2"><i class="fas fa-align-left me-1"></i> Description</h6>
                    <p style="font-size:0.9rem;">${escapeHtml(incident.description) || 'No description provided'}</p>
                </div>
                <div class="card-resq p-3">
                    <h6 class="text-accent mb-2"><i class="fas fa-clock me-1"></i> Timeline</h6>
                    ${timelineHtml || '<p class="text-muted-resq">No timeline data</p>'}
                </div>
            </div>
        </div>
        ${incident.qr_code ? `<div class="text-center mt-3"><img src="/static/${incident.qr_code}" alt="QR" style="max-width:120px;border-radius:8px;"></div>` : ''}
    `;

    new bootstrap.Modal(modal).show();
}

// ── Offline Detection ──────────────────────────────
window.addEventListener('online', () => {
    const badge = document.getElementById('offline-badge');
    if (badge) badge.classList.remove('visible');
    showToast('You are back online! Syncing pending requests...', 'success');
    syncOfflineQueue();
});

window.addEventListener('offline', () => {
    const badge = document.getElementById('offline-badge');
    if (badge) badge.classList.add('visible');
    showToast('You are offline. Requests will be queued.', 'warning');
});

// ── Offline Queue Management ───────────────────────
function getOfflineQueue() {
    try {
        return JSON.parse(localStorage.getItem('resqlink_offline_queue') || '[]');
    } catch { return []; }
}

function addToOfflineQueue(data) {
    const queue = getOfflineQueue();
    data.local_id = Date.now();
    data.queued_at = new Date().toISOString();
    queue.push(data);
    localStorage.setItem('resqlink_offline_queue', JSON.stringify(queue));
    updateOfflineQueueUI();
    showToast('Request saved to offline queue', 'info');
}

function syncOfflineQueue() {
    const queue = getOfflineQueue();
    if (queue.length === 0) return;

    const syncProgress = document.getElementById('sync-progress');
    if (syncProgress) syncProgress.classList.add('visible');

    fetch('/api/sync', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ requests: queue })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            localStorage.removeItem('resqlink_offline_queue');
            updateOfflineQueueUI();
            localStorage.setItem('resqlink_last_sync', new Date().toISOString());
            showToast(`Synced ${data.total_synced} requests successfully!`, 'success');
        }
        if (syncProgress) syncProgress.classList.remove('visible');
    })
    .catch(() => {
        showToast('Sync failed. Will retry later.', 'danger');
        if (syncProgress) syncProgress.classList.remove('visible');
    });
}

function updateOfflineQueueUI() {
    const queue = getOfflineQueue();
    const counter = document.getElementById('offline-queue-count');
    if (counter) counter.textContent = queue.length;

    const lastSync = localStorage.getItem('resqlink_last_sync');
    const lastSyncEl = document.getElementById('last-sync-time');
    if (lastSyncEl) lastSyncEl.textContent = lastSync ? formatDateTime(lastSync) : 'Never';
}

// Initialize offline queue UI on load
document.addEventListener('DOMContentLoaded', updateOfflineQueueUI);

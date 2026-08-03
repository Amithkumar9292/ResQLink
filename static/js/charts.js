/**
 * ══════════════════════════════════════════════════
 *  ResQLink - Charts Module (Chart.js)
 *  Dashboard chart configurations for analytics.
 * ══════════════════════════════════════════════════
 */

// ── Chart Color Palette ────────────────────────────
const chartColors = {
    blue: 'rgba(0, 212, 255, 1)',
    blueFade: 'rgba(0, 212, 255, 0.2)',
    cyan: 'rgba(0, 245, 212, 1)',
    cyanFade: 'rgba(0, 245, 212, 0.2)',
    orange: 'rgba(255, 107, 53, 1)',
    orangeFade: 'rgba(255, 107, 53, 0.2)',
    red: 'rgba(255, 68, 68, 1)',
    redFade: 'rgba(255, 68, 68, 0.2)',
    green: 'rgba(0, 200, 83, 1)',
    greenFade: 'rgba(0, 200, 83, 0.2)',
    purple: 'rgba(168, 85, 247, 1)',
    purpleFade: 'rgba(168, 85, 247, 0.2)',
    yellow: 'rgba(255, 217, 61, 1)',
    yellowFade: 'rgba(255, 217, 61, 0.2)',
    grid: 'rgba(255, 255, 255, 0.06)',
    text: 'rgba(136, 146, 176, 1)',
};

const doughnutPalette = [
    chartColors.red, chartColors.blue, chartColors.orange,
    chartColors.green, chartColors.purple, chartColors.yellow,
    chartColors.cyan, '#ff69b4'
];

// ── Global Chart.js Defaults ───────────────────────
Chart.defaults.color = chartColors.text;
Chart.defaults.font.family = "'Inter', 'Segoe UI', sans-serif";
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.legend.labels.padding = 15;

// ── Chart Instances ────────────────────────────────
let chartInstances = {};

function destroyChart(key) {
    if (chartInstances[key]) {
        chartInstances[key].destroy();
        chartInstances[key] = null;
    }
}

// ── Disaster Category Distribution (Doughnut) ──────
function initCategoryChart(canvasId) {
    fetch('/api/charts/category')
        .then(res => res.json())
        .then(data => {
            destroyChart('category');
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            chartInstances.category = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels,
                    datasets: [{
                        data: data.data,
                        backgroundColor: doughnutPalette.slice(0, data.labels.length),
                        borderColor: 'rgba(10, 14, 26, 0.8)',
                        borderWidth: 3,
                        hoverOffset: 10,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '65%',
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: { font: { size: 11 }, padding: 12 }
                        },
                        tooltip: {
                            backgroundColor: 'rgba(20, 25, 48, 0.95)',
                            borderColor: 'rgba(0, 212, 255, 0.3)',
                            borderWidth: 1,
                            titleFont: { size: 13, weight: '600' },
                            bodyFont: { size: 12 },
                            padding: 12,
                            cornerRadius: 8,
                        }
                    },
                    animation: {
                        animateRotate: true,
                        duration: 1500,
                    }
                }
            });
        })
        .catch(err => console.error('Category chart error:', err));
}

// ── Incident Timeline (Line Chart) ─────────────────
function initTimelineChart(canvasId) {
    fetch('/api/charts/timeline')
        .then(res => res.json())
        .then(data => {
            destroyChart('timeline');
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            chartInstances.timeline = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels.map(d => {
                        const date = new Date(d);
                        return date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
                    }),
                    datasets: [{
                        label: 'Incidents',
                        data: data.data,
                        borderColor: chartColors.blue,
                        backgroundColor: chartColors.blueFade,
                        fill: true,
                        tension: 0.4,
                        pointBackgroundColor: chartColors.blue,
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        pointRadius: 5,
                        pointHoverRadius: 8,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: {
                            grid: { color: chartColors.grid, drawBorder: false },
                            ticks: { font: { size: 11 } }
                        },
                        y: {
                            beginAtZero: true,
                            grid: { color: chartColors.grid, drawBorder: false },
                            ticks: { font: { size: 11 }, stepSize: 1 }
                        }
                    },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: 'rgba(20, 25, 48, 0.95)',
                            borderColor: 'rgba(0, 212, 255, 0.3)',
                            borderWidth: 1,
                            padding: 12,
                            cornerRadius: 8,
                        }
                    },
                    animation: { duration: 1500 }
                }
            });
        })
        .catch(err => console.error('Timeline chart error:', err));
}

// ── Agency Performance (Bar Chart) ─────────────────
function initPerformanceChart(canvasId) {
    fetch('/api/charts/performance')
        .then(res => res.json())
        .then(data => {
            destroyChart('performance');
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            chartInstances.performance = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels.map(l => l.length > 15 ? l.substring(0, 15) + '...' : l),
                    datasets: [
                        {
                            label: 'Resolved',
                            data: data.resolved,
                            backgroundColor: chartColors.green,
                            borderRadius: 6,
                            barThickness: 18,
                        },
                        {
                            label: 'Active',
                            data: data.active,
                            backgroundColor: chartColors.orange,
                            borderRadius: 6,
                            barThickness: 18,
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y',
                    scales: {
                        x: {
                            stacked: true,
                            grid: { color: chartColors.grid, drawBorder: false },
                            ticks: { font: { size: 11 } }
                        },
                        y: {
                            stacked: true,
                            grid: { display: false },
                            ticks: { font: { size: 11 } }
                        }
                    },
                    plugins: {
                        legend: { position: 'top', labels: { font: { size: 11 } } },
                        tooltip: {
                            backgroundColor: 'rgba(20, 25, 48, 0.95)',
                            borderColor: 'rgba(0, 212, 255, 0.3)',
                            borderWidth: 1,
                            padding: 12,
                            cornerRadius: 8,
                        }
                    },
                    animation: { duration: 1500 }
                }
            });
        })
        .catch(err => console.error('Performance chart error:', err));
}

// ── Resource Consumption (Stacked Bar) ─────────────
function initResourceChart(canvasId) {
    fetch('/api/charts/resources')
        .then(res => res.json())
        .then(data => {
            destroyChart('resources');
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            chartInstances.resources = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: 'Available',
                            data: data.available,
                            backgroundColor: chartColors.green,
                            borderRadius: 4,
                        },
                        {
                            label: 'In Use',
                            data: data.in_use,
                            backgroundColor: chartColors.orange,
                            borderRadius: 4,
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: {
                            stacked: true,
                            grid: { display: false },
                            ticks: { font: { size: 11 } }
                        },
                        y: {
                            stacked: true,
                            grid: { color: chartColors.grid, drawBorder: false },
                            ticks: { font: { size: 11 } }
                        }
                    },
                    plugins: {
                        legend: { position: 'top', labels: { font: { size: 11 } } },
                        tooltip: {
                            backgroundColor: 'rgba(20, 25, 48, 0.95)',
                            borderColor: 'rgba(0, 212, 255, 0.3)',
                            borderWidth: 1,
                            padding: 12,
                            cornerRadius: 8,
                        }
                    },
                    animation: { duration: 1500 }
                }
            });
        })
        .catch(err => console.error('Resource chart error:', err));
}

// ── Refresh All Charts ─────────────────────────────
function refreshAllCharts() {
    const chartConfigs = [
        { id: 'categoryChart', init: initCategoryChart },
        { id: 'timelineChart', init: initTimelineChart },
        { id: 'performanceChart', init: initPerformanceChart },
        { id: 'resourceChart', init: initResourceChart },
    ];
    chartConfigs.forEach(c => {
        if (document.getElementById(c.id)) c.init(c.id);
    });
}

// =====================================================================
// FitSphere AI - Main JavaScript
// General site-wide interactions (charts, animations, helpers)
// =====================================================================

document.addEventListener("DOMContentLoaded", function () {
    // Auto-dismiss alerts after 5 seconds
    document.querySelectorAll(".fs-alert").forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });

    // Animate stat numbers on dashboard
    document.querySelectorAll("[data-count]").forEach(function (el) {
        const target = parseFloat(el.getAttribute("data-count"));
        let current = 0;
        const step = target / 30;
        const isFloat = target % 1 !== 0;
        const interval = setInterval(function () {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(interval);
            }
            el.textContent = isFloat ? current.toFixed(1) : Math.round(current);
        }, 25);
    });
});

// Shared chart color palette
const FS_COLORS = {
    primary: "#00e0a4",
    primaryDark: "#00b386",
    accent: "#6c5ce7",
    warn: "#ffb020",
    danger: "#ff5c5c",
    grid: "#e9edf3",
};

function fsLineChart(canvasId, labels, data, label) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: label,
                data: data,
                borderColor: FS_COLORS.primary,
                backgroundColor: "rgba(0,224,164,0.12)",
                fill: true,
                tension: 0.35,
                pointBackgroundColor: FS_COLORS.primaryDark,
                pointRadius: 4,
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false } },
                y: { grid: { color: FS_COLORS.grid } }
            }
        }
    });
}

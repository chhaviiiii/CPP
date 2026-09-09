// CourseInsights — global JS (page-specific logic lives in the templates)

function showNotification(message, type = 'info') {
    const alertClass = type === 'error' ? 'alert-danger' : 'alert-info';
    const icon = type === 'error' ? 'fas fa-exclamation-triangle' : 'fas fa-info-circle';

    const el = document.createElement('div');
    el.className = `alert ${alertClass} alert-dismissible fade show position-fixed notification-toast`;

    const iconEl = document.createElement('i');
    iconEl.className = `${icon} me-2`;
    el.appendChild(iconEl);
    el.appendChild(document.createTextNode(String(message)));

    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'btn-close';
    closeButton.dataset.bsDismiss = 'alert';
    closeButton.setAttribute('aria-label', 'Close');
    el.appendChild(closeButton);
    document.body.appendChild(el);

    setTimeout(() => { if (el.parentNode) el.remove(); }, 5000);
}

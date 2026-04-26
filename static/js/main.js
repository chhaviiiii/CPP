// CourseInsights — global JS (page-specific logic lives in the templates)

function showNotification(message, type = 'info') {
    const alertClass = type === 'error' ? 'alert-danger' : 'alert-info';
    const icon = type === 'error' ? 'fas fa-exclamation-triangle' : 'fas fa-info-circle';

    const el = document.createElement('div');
    el.className = `alert ${alertClass} alert-dismissible fade show position-fixed`;
    el.style.cssText = 'top:20px;right:20px;z-index:9999;min-width:300px;';
    el.innerHTML = `<i class="${icon} me-2"></i>${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
    document.body.appendChild(el);

    setTimeout(() => { if (el.parentNode) el.remove(); }, 5000);
}

// Modern Survey Analysis System JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initializeFileUpload();
    initializeAnimations();
    initializeAlerts();
    initializeDragAndDrop();
    initializeScrollAnimations();
});

function initializeFileUpload() {
    const uploadForm = document.getElementById('uploadForm');
    const uploadBtn = document.getElementById('uploadBtn');
    const fileInput = document.getElementById('file');
    const uploadArea = document.getElementById('uploadArea');

    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            console.log('Form submitted');
            console.log('File input files:', fileInput.files);
            
            // Check if file is selected
            if (!fileInput.files || fileInput.files.length === 0) {
                e.preventDefault();
                alert('Please select a file first!');
                return false;
            }
            
            // Show loading state with animation
            uploadBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Processing Your Data...';
            uploadBtn.disabled = true;
            uploadBtn.classList.add('pulse');
            
            // Add loading class to form
            uploadForm.classList.add('loading');
            
            // Show progress indicator
            showProgressIndicator();
        });
    }

    // File input change handler
    if (fileInput) {
        fileInput.addEventListener('change', function(e) {
            console.log('File input changed:', e.target.files);
            handleFileSelection(e.target.files[0]);
        });
    }

    // Upload area click handler
    if (uploadArea) {
        uploadArea.addEventListener('click', function() {
            fileInput.click();
        });
    }
}

function handleFileSelection(file) {
    if (!file) return;
    
    // Validate file type
    if (!file.name.toLowerCase().endsWith('.csv')) {
        showNotification('Please select a CSV file.', 'error');
        return;
    }
    
    // Show file info
    const fileName = file.name;
    const fileSize = (file.size / 1024 / 1024).toFixed(2);
    
    // Update upload area
    const uploadArea = document.getElementById('uploadArea');
    const uploadBtn = document.getElementById('uploadBtn');
    
    if (uploadArea) {
        uploadArea.innerHTML = `
            <div class="feature-icon mx-auto mb-3" style="background: #002145;">
                <i class="fas fa-check"></i>
            </div>
            <h4 class="mb-3 text-success">File Selected!</h4>
            <p class="text-muted mb-2"><strong>${fileName}</strong></p>
            <p class="text-muted mb-4">Size: ${fileSize} MB</p>
            <button type="button" class="btn btn-outline-primary" onclick="document.getElementById('file').click()">
                <i class="fas fa-folder-open me-2"></i>
                Choose Different File
            </button>
        `;
    }
    
    if (uploadBtn) {
        uploadBtn.innerHTML = `<i class="fas fa-magic me-2"></i>Generate Reports for ${fileName}`;
        uploadBtn.classList.remove('disabled');
    }
}

function initializeAnimations() {
    // Add staggered animations to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach(function(card, index) {
        setTimeout(function() {
            card.style.opacity = '0';
            card.style.transform = 'translateY(30px)';
            card.style.transition = 'all 0.6s ease-out';
            
            setTimeout(function() {
                card.style.opacity = '1';
                card.style.transform = 'translateY(0)';
            }, 100);
        }, index * 150);
    });
}

function initializeAlerts() {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            if (alert && alert.parentNode) {
                alert.style.transition = 'all 0.3s ease-out';
                alert.style.opacity = '0';
                alert.style.transform = 'translateX(100%)';
                
                setTimeout(function() {
                    if (alert.parentNode) {
                        alert.parentNode.removeChild(alert);
                    }
                }, 300);
            }
        }, 5000);
    });
}

function initializeDragAndDrop() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('file');
    
    if (!uploadArea || !fileInput) return;
    
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            const file = files[0];
            if (file.name.toLowerCase().endsWith('.csv')) {
                fileInput.files = files;
                handleFileSelection(file);
            } else {
                showNotification('Please drop a CSV file.', 'error');
            }
        }
    });
}

function initializeScrollAnimations() {
    // Intersection Observer for scroll animations
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
            }
        });
    }, observerOptions);
    
    // Observe all cards and feature icons
    document.querySelectorAll('.card, .feature-icon').forEach(function(el) {
        observer.observe(el);
    });
}

function showProgressIndicator() {
    // Create progress indicator
    const progressHTML = `
        <div class="progress-indicator mt-4">
            <div class="progress mb-3">
                <div class="progress-bar progress-bar-striped progress-bar-animated" 
                     role="progressbar" style="width: 0%"></div>
            </div>
            <p class="text-center text-muted">Processing your survey data...</p>
        </div>
    `;
    
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.insertAdjacentHTML('beforeend', progressHTML);
        
        // Animate progress bar
        const progressBar = uploadForm.querySelector('.progress-bar');
        let progress = 0;
        const interval = setInterval(function() {
            progress += Math.random() * 15;
            if (progress > 90) progress = 90;
            progressBar.style.width = progress + '%';
            
            if (progress >= 90) {
                clearInterval(interval);
            }
        }, 200);
    }
}

function showNotification(message, type = 'info') {
    const alertClass = type === 'error' ? 'alert-danger' : 'alert-info';
    const icon = type === 'error' ? 'fas fa-exclamation-triangle' : 'fas fa-info-circle';
    
    const notification = document.createElement('div');
    notification.className = `alert ${alertClass} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        <i class="${icon} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(function() {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Download all files function
function downloadAll() {
    const downloadLinks = document.querySelectorAll('a[href*="download"]');
    downloadLinks.forEach(function(link, index) {
        setTimeout(function() {
            link.click();
        }, index * 500); // Stagger downloads by 500ms
    });
}

// Copy to clipboard function
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        // Show success message
        const toast = document.createElement('div');
        toast.className = 'toast position-fixed top-0 end-0 m-3';
        toast.innerHTML = `
            <div class="toast-header">
                <i class="fas fa-check-circle text-success me-2"></i>
                <strong class="me-auto">Success</strong>
                <button type="button" class="btn-close" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">
                Copied to clipboard!
            </div>
        `;
        document.body.appendChild(toast);
        
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remove toast after it's hidden
        toast.addEventListener('hidden.bs.toast', function() {
            document.body.removeChild(toast);
        });
    });
}

// File drag and drop functionality
function setupDragAndDrop() {
    const fileInput = document.getElementById('file');
    const uploadArea = document.querySelector('.card-body');
    
    if (!fileInput || !uploadArea) return;
    
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });
    
    uploadArea.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
    });
    
    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            const file = files[0];
            if (file.name.toLowerCase().endsWith('.csv')) {
                fileInput.files = files;
                fileInput.dispatchEvent(new Event('change'));
            } else {
                alert('Please drop a CSV file.');
            }
        }
    });
}

// Initialize drag and drop when page loads
document.addEventListener('DOMContentLoaded', setupDragAndDrop);

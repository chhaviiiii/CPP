// CourseInsights — upload page behaviour (loaded from index.html)

document.addEventListener('DOMContentLoaded', function () {
    const fileInput = document.getElementById('file');
    const uploadArea = document.getElementById('uploadArea');
    const uploadIcon = document.getElementById('uploadIcon');
    const uploadTitle = document.getElementById('uploadTitle');
    const uploadSubtitle = document.getElementById('uploadSubtitle');
    const browseBtn = document.getElementById('browseBtn');
    const uploadBtn = document.getElementById('uploadBtn');
    const uploadForm = document.getElementById('uploadForm');

    if (!uploadForm) return;

    browseBtn.addEventListener('click', function () { fileInput.click(); });

    uploadArea.addEventListener('click', function (e) {
        if (e.target !== browseBtn && !browseBtn.contains(e.target)) fileInput.click();
    });

    fileInput.addEventListener('change', function () {
        if (fileInput.files.length > 0) showFileSelected(fileInput.files[0]);
    });

    uploadArea.addEventListener('dragover', function (e) {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    uploadArea.addEventListener('dragleave', function (e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
    });
    uploadArea.addEventListener('drop', function (e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file && file.name.toLowerCase().endsWith('.csv')) {
            fileInput.files = e.dataTransfer.files;
            showFileSelected(file);
        } else {
            uploadSubtitle.textContent = 'Please drop a CSV file.';
            uploadSubtitle.classList.add('text-danger');
        }
    });

    function showFileSelected(file) {
        const sizeMB = (file.size / 1024 / 1024).toFixed(2);
        const check = document.createElement('i');
        check.className = 'fas fa-check';
        uploadIcon.replaceChildren(check);
        uploadIcon.classList.add('success');
        uploadTitle.textContent = file.name;
        uploadSubtitle.classList.remove('text-danger');
        uploadSubtitle.textContent = sizeMB + ' MB — click to change';
    }

    uploadForm.addEventListener('submit', function () {
        const spinner = document.createElement('span');
        spinner.className = 'spinner-border spinner-border-sm me-2';
        uploadBtn.replaceChildren(spinner, document.createTextNode('Processing…'));
        uploadBtn.disabled = true;
    });

    // Report-type selection
    const cardInstructor = document.getElementById('card-instructor');
    const cardSection = document.getElementById('card-section');
    const optInstructor = document.getElementById('opt_instructor');
    const optSection = document.getElementById('opt_section');

    function updateSelection() {
        cardInstructor.classList.toggle('selected', optInstructor.checked);
        cardSection.classList.toggle('selected', optSection.checked);
    }
    cardInstructor.addEventListener('click', function () { optInstructor.checked = true; updateSelection(); });
    cardSection.addEventListener('click', function () { optSection.checked = true; updateSelection(); });
    optInstructor.addEventListener('change', updateSelection);
    optSection.addEventListener('change', updateSelection);
    updateSelection();
});

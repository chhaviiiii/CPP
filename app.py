from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import os
import shutil
import zipfile
import io
import re
import uuid
from werkzeug.utils import secure_filename
from survey_analyzer import SurveyAnalysisPDFSystem
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis

app = Flask(__name__)

# Secret key must be set via environment variable — no insecure fallback
_secret = os.environ.get('SECRET_KEY')
if not _secret:
    import secrets
    _secret = secrets.token_hex(32)
app.secret_key = _secret

app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB limit

# Security headers applied to every response
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Cache-Control'] = 'no-store'
    return response

UPLOAD_FOLDER = 'uploads'
RESULTS_FOLDER = 'results'
ALLOWED_EXTENSIONS = {'csv'}
VALID_ANALYSIS_TYPES = {'instructor_section_reports', 'course_section_analysis_report'}
_UUID_RE = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$', re.I)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def valid_session_id(session_id):
    return bool(_UUID_RE.match(session_id))


def clear_all_sessions():
    """Wipe all previous sessions — each run is fresh."""
    for folder in (RESULTS_FOLDER, UPLOAD_FOLDER):
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder, exist_ok=True)


def move_pdfs(source_folder, dest_folder):
    """Walk source_folder, move every PDF to dest_folder, then remove source."""
    if not os.path.exists(source_folder):
        return
    for root, _, files in os.walk(source_folder):
        for name in files:
            if name.endswith('.pdf'):
                shutil.move(os.path.join(root, name), os.path.join(dest_folder, name))
    shutil.rmtree(source_folder, ignore_errors=True)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        flash('No file selected.')
        return redirect(url_for('index'))

    file = request.files['file']
    if not file or file.filename == '':
        flash('No file selected.')
        return redirect(url_for('index'))

    if not allowed_file(file.filename):
        flash('Please upload a CSV file.')
        return redirect(url_for('index'))

    analysis_type = request.form.get('analysis_type', '')
    if analysis_type not in VALID_ANALYSIS_TYPES:
        flash('Invalid analysis type selected.')
        return redirect(url_for('index'))

    try:
        clear_all_sessions()

        session_id = str(uuid.uuid4())
        session_folder = os.path.join(RESULTS_FOLDER, session_id)
        os.makedirs(session_folder, exist_ok=True)

        filename = secure_filename(file.filename)
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)

        if analysis_type == 'instructor_section_reports':
            analyzer = SurveyAnalysisPDFSystem(file_path, 'facilitator')
            analyzer.generate_all_pdf_reports()
            move_pdfs('analysis_pdf_reports', session_folder)
        else:
            analyzer = ComprehensiveCourseSectionAnalysis([file_path], filter_sections=None)
            analyzer.generate_all_section_reports()
            move_pdfs('course_section_analysis_reports', session_folder)

        os.remove(file_path)

        pdf_files = sorted(f for f in os.listdir(session_folder) if f.endswith('.pdf'))

        if not pdf_files:
            flash('No reports were generated. Please check your CSV file format.')
            return redirect(url_for('index'))

        return render_template('results.html',
                               session_id=session_id,
                               pdf_files=pdf_files,
                               total_files=len(pdf_files),
                               analysis_type=analysis_type)

    except Exception as e:
        flash(f'Error processing file: {str(e)}')
        return redirect(url_for('index'))


def safe_session_path(session_id, filename=None):
    """Return an absolute path inside the session folder, or None if it would escape."""
    base = os.path.realpath(os.path.join(RESULTS_FOLDER, session_id))
    if filename:
        target = os.path.realpath(os.path.join(base, secure_filename(filename)))
        if not target.startswith(base + os.sep):
            return None
        return target
    return base


@app.route('/download/<session_id>/<filename>')
def download_file(session_id, filename):
    if not valid_session_id(session_id):
        flash('Invalid request.')
        return redirect(url_for('index'))

    file_path = safe_session_path(session_id, filename)
    if not file_path or not os.path.isfile(file_path):
        flash('File not found.')
        return redirect(url_for('index'))

    return send_file(file_path, as_attachment=True)


@app.route('/download-all/<session_id>')
def download_all(session_id):
    if not valid_session_id(session_id):
        flash('Invalid request.')
        return redirect(url_for('index'))

    session_folder = safe_session_path(session_id)
    if not session_folder or not os.path.isdir(session_folder):
        flash('Results not found.')
        return redirect(url_for('index'))

    pdf_files = sorted(f for f in os.listdir(session_folder) if f.endswith('.pdf'))
    if not pdf_files:
        flash('No reports found.')
        return redirect(url_for('index'))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in pdf_files:
            zf.write(os.path.join(session_folder, name), name)
    buf.seek(0)

    return send_file(buf,
                     as_attachment=True,
                     download_name='CourseInsights_Reports.zip',
                     mimetype='application/zip')


if __name__ == '__main__':
    # Localhost only — data never leaves the local machine
    app.run(debug=False, host='127.0.0.1', port=3000)

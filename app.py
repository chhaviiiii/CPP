from flask import (
    Flask, render_template, request, redirect, url_for, flash,
    send_file, session, after_this_request,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
import os
import sys
import shutil
import time
import zipfile
import io
import re
import uuid
import secrets
import logging
import contextlib
from datetime import timedelta
from functools import wraps
from survey_analyzer import SurveyAnalysisPDFSystem
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis

logging.basicConfig(level=logging.WARNING)
log = logging.getLogger(__name__)

IS_PRODUCTION = any(
    os.environ.get(name)
    for name in ('RAILWAY_ENVIRONMENT', 'FLY_APP_NAME', 'FLY_MACHINE_ID')
)
if IS_PRODUCTION:
    # Prevent framework tracebacks (which can echo row values) from reaching logs.
    sys.tracebacklimit = 0

# Age (seconds) after which orphaned uploads/results in /tmp are swept.
MAX_FILE_AGE = int(os.environ.get('MAX_FILE_AGE_SECONDS', '3600'))

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = IS_PRODUCTION
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
app.config['PROPAGATE_EXCEPTIONS'] = False

if IS_PRODUCTION:
    secret = os.environ.get('SECRET_KEY', '')
    if not secret:
        raise RuntimeError('SECRET_KEY must be set in production.')
    app.secret_key = secret
else:
    app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri='memory://',
)

TMP            = '/tmp'
UPLOAD_FOLDER  = os.path.join(TMP, 'ci_uploads')
RESULTS_FOLDER = os.path.join(TMP, 'ci_results')

ALLOWED_EXTENSIONS   = {'csv'}
VALID_ANALYSIS_TYPES = {'instructor_section_reports', 'course_section_analysis_report'}
_UUID_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$', re.I
)
_OPERATOR_RE = re.compile(r'^[A-Za-z0-9._@+\-]{2,80}$')

os.makedirs(UPLOAD_FOLDER,  exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)


def audit(action, **fields):
    """Record an accountability event without survey content or filenames."""
    operator = fields.pop('operator', None) or session.get('operator', 'anonymous')
    extra = ' '.join(f'{k}={v}' for k, v in fields.items() if v is not None)
    log.warning('AUDIT action=%s operator=%s %s', action, operator, extra)


# ── Security headers ──────────────────────────────────────────────────────────
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options']        = 'DENY'
    response.headers['X-XSS-Protection']       = '1; mode=block'
    response.headers['Referrer-Policy']        = 'no-referrer'
    response.headers['Cache-Control']          = 'no-store'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Permissions-Policy']     = 'geolocation=(), microphone=(), camera=()'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "font-src 'self'; img-src 'self' data:; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    return response


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return exc
    log.error('Unhandled error (%s)', type(exc).__name__)
    return 'An internal error occurred.', 500


@app.before_request
def _sweep_on_request():
    if request.path != '/health':
        sweep_stale_files()


# ── Password gate ─────────────────────────────────────────────────────────────
APP_PASSWORD = os.environ.get('APP_PASSWORD', '')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not APP_PASSWORD:
            return 'Application is not configured for access.', 503
        if not session.get('authenticated') or not session.get('operator'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit('5 per 15 minutes', methods=['POST'])
def login():
    if request.method == 'POST':
        supplied = request.form.get('password', '')
        operator = request.form.get('operator', '').strip()
        if not _OPERATOR_RE.match(operator):
            flash('Enter your UBC CWL username or staff identifier.')
            return render_template('login.html')
        if APP_PASSWORD and secrets.compare_digest(supplied, APP_PASSWORD):
            session.clear()
            session.permanent = True
            session['authenticated'] = True
            session['operator'] = operator
            audit('login')
            return redirect('/')
        audit('login_failed', operator=operator)
        flash('Incorrect password.')
    return render_template('login.html')


@app.route('/logout')
def logout():
    if session.get('authenticated'):
        audit('logout')
    session.clear()
    return redirect('/')


# ── Health check ──────────────────────────────────────────────────────────────
@app.route('/health')
def health():
    return 'ok', 200


# ── Helpers ───────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def sweep_stale_files():
    """Remove uploads/results older than MAX_FILE_AGE (crash / abandoned-session cleanup)."""
    cutoff = time.time() - MAX_FILE_AGE
    for folder in (UPLOAD_FOLDER, RESULTS_FOLDER):
        try:
            for entry in os.scandir(folder):
                try:
                    if entry.stat().st_mtime < cutoff:
                        if entry.is_dir():
                            shutil.rmtree(entry.path, ignore_errors=True)
                        else:
                            os.remove(entry.path)
                except OSError:
                    pass
        except OSError:
            pass

def valid_session_id(sid):
    return bool(_UUID_RE.match(sid))

def clear_all_sessions():
    for folder in (RESULTS_FOLDER, UPLOAD_FOLDER):
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder, exist_ok=True)

def move_pdfs(source_folder, dest_folder):
    if not os.path.exists(source_folder):
        return
    for root, _, files in os.walk(source_folder):
        for name in files:
            if name.endswith('.pdf'):
                shutil.move(os.path.join(root, name), os.path.join(dest_folder, name))
    shutil.rmtree(source_folder, ignore_errors=True)

def safe_session_path(sid, filename=None):
    base = os.path.realpath(os.path.join(RESULTS_FOLDER, sid))
    if filename:
        target = os.path.realpath(os.path.join(base, filename))
        if not target.startswith(base + os.sep):
            return None
        return target
    return base

def delete_path(path):
    try:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass

def delete_session_folder(sid):
    folder = safe_session_path(sid)
    if folder:
        delete_path(folder)


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if not APP_PASSWORD:
        return 'Application is not configured for access.', 503
    if not session.get('authenticated') or not session.get('operator'):
        return render_template('login.html')
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files:
        flash('No file selected.')
        return redirect('/')

    file = request.files['file']
    if not file or file.filename == '':
        flash('No file selected.')
        return redirect('/')

    if not allowed_file(file.filename):
        flash('Please upload a CSV file.')
        return redirect('/')

    analysis_type = request.form.get('analysis_type', '')
    if analysis_type not in VALID_ANALYSIS_TYPES:
        flash('Invalid analysis type selected.')
        return redirect('/')

    file_path = None
    try:
        clear_all_sessions()

        sid = str(uuid.uuid4())
        session_folder = os.path.join(RESULTS_FOLDER, sid)
        os.makedirs(session_folder, exist_ok=True)

        # Store the upload under a random name so instructor/course names in the
        # original filename are never written to disk or logs.
        file_path = os.path.join(UPLOAD_FOLDER, sid + '.csv')
        file.save(file_path)
        audit('upload', analysis_type=analysis_type, session=sid)

        # Analyzer print() calls can include instructor names; keep them off logs.
        with contextlib.redirect_stdout(io.StringIO()):
            if analysis_type == 'instructor_section_reports':
                output_dir = os.path.join(TMP, 'analysis_pdf_reports')
                analyzer = SurveyAnalysisPDFSystem(file_path, 'facilitator')
                analyzer.output_dir = output_dir
                analyzer.generate_all_pdf_reports()
                move_pdfs(output_dir, session_folder)
            else:
                output_dir = os.path.join(TMP, 'course_section_analysis_reports')
                analyzer = ComprehensiveCourseSectionAnalysis([file_path], filter_sections=None)
                analyzer.base_output_dir = output_dir
                analyzer.generate_all_section_reports()
                move_pdfs(output_dir, session_folder)

        pdf_files = sorted(f for f in os.listdir(session_folder) if f.endswith('.pdf'))
        if not pdf_files:
            flash('No reports were generated. Please check your CSV file format.')
            return redirect('/')

        audit('reports_generated', analysis_type=analysis_type, session=sid,
              report_count=len(pdf_files))
        return render_template('results.html',
                               session_id=sid,
                               pdf_files=pdf_files,
                               total_files=len(pdf_files),
                               analysis_type=analysis_type)

    except Exception:
        log.error('Upload processing failed (%s)', type(sys.exc_info()[1]).__name__)
        audit('upload_failed', analysis_type=analysis_type)
        flash('Error processing file. Please confirm the CSV is a Qualtrics '
              'label export and try again.')
        return redirect('/')
    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass


@app.route('/download/<sid>/<filename>')
@login_required
def download_file(sid, filename):
    if not valid_session_id(sid):
        flash('Invalid request.')
        return redirect('/')
    file_path = safe_session_path(sid, filename)
    if not file_path or not os.path.isfile(file_path):
        flash('File not found.')
        return redirect('/')
    audit('download', session=sid)

    @after_this_request
    def _delete_after_download(response):
        delete_path(file_path)
        folder = safe_session_path(sid)
        try:
            if folder and os.path.isdir(folder) and not os.listdir(folder):
                delete_path(folder)
        except OSError:
            pass
        return response

    return send_file(file_path, as_attachment=True)


@app.route('/download-all/<sid>')
@login_required
def download_all(sid):
    if not valid_session_id(sid):
        flash('Invalid request.')
        return redirect('/')
    session_folder = safe_session_path(sid)
    if not session_folder or not os.path.isdir(session_folder):
        flash('Results not found.')
        return redirect('/')
    pdf_files = sorted(f for f in os.listdir(session_folder) if f.endswith('.pdf'))
    if not pdf_files:
        flash('No reports found.')
        return redirect('/')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in pdf_files:
            zf.write(os.path.join(session_folder, name), name)
    buf.seek(0)
    audit('download_all', session=sid, report_count=len(pdf_files))

    @after_this_request
    def _delete_session(response):
        delete_session_folder(sid)
        return response

    return send_file(buf,
                     as_attachment=True,
                     download_name='CourseInsights_Reports.zip',
                     mimetype='application/zip')


@app.route('/discard/<sid>', methods=['POST', 'GET'])
@login_required
def discard_session(sid):
    if valid_session_id(sid):
        delete_session_folder(sid)
        audit('discard', session=sid)
    return redirect('/')


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(debug=False, host='0.0.0.0', port=port)

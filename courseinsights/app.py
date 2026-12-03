from flask import (
    Flask, render_template, request, redirect, url_for, flash,
    send_file, session, after_this_request,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
import ipaddress
import json
import os
import sys
import shutil
import time
import tempfile
import zipfile
import io
import re
import uuid
import secrets
import logging
import contextlib
import csv
import hashlib
import hmac
import threading
from datetime import timedelta
from functools import wraps
from survey_analyzer import SurveyAnalysisPDFSystem
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis
from csv_intake import IntakeError, UNASSIGNED_INSTRUCTOR, UNASSIGNED_VALUES, normalize_upload

logging.basicConfig(level=logging.WARNING)
log = logging.getLogger(__name__)

IS_PRODUCTION = (
    os.environ.get('APP_ENV', '').lower() == 'production'
    or any(os.environ.get(name) for name in ('RAILWAY_ENVIRONMENT', 'FLY_APP_NAME', 'FLY_MACHINE_ID'))
)
if IS_PRODUCTION:
    # Prevent framework tracebacks (which can echo row values) from reaching logs.
    sys.tracebacklimit = 0

# Files created by the application are private to the container user.
os.umask(0o077)

# Age (seconds) after which orphaned uploads/results in /tmp are swept.
try:
    MAX_FILE_AGE = max(300, min(int(os.environ.get('MAX_FILE_AGE_SECONDS', '3600')), 86400))
except ValueError:
    MAX_FILE_AGE = 3600

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20 MB
app.config['SESSION_COOKIE_NAME'] = (
    '__Host-courseinsights_session' if IS_PRODUCTION else 'courseinsights_session'
)
app.config['SESSION_COOKIE_PATH'] = '/'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = IS_PRODUCTION
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
app.config['SESSION_REFRESH_EACH_REQUEST'] = False
app.config['PROPAGATE_EXCEPTIONS'] = False
if IS_PRODUCTION:
    app.config['TRUSTED_HOSTS'] = [
        host.strip()
        for host in os.environ.get(
            'TRUSTED_HOSTS', 'cpp.fly.dev'
        ).split(',')
        if host.strip()
    ]

if IS_PRODUCTION:
    secret = os.environ.get('SECRET_KEY', '')
    if not secret:
        raise RuntimeError('SECRET_KEY must be set in production.')
    app.secret_key = secret
else:
    app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)


def rate_limit_key():
    """Use Fly's authenticated client-IP header, with a safe local fallback."""
    if IS_PRODUCTION:
        candidate = request.headers.get('Fly-Client-IP', '')
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    return get_remote_address()


limiter = Limiter(
    rate_limit_key,
    app=app,
    default_limits=[],
    storage_uri='memory://',
)

TMP            = tempfile.gettempdir()
UPLOAD_FOLDER  = os.path.join(TMP, 'ci_uploads')
RESULTS_FOLDER = os.path.join(TMP, 'ci_results')

ALLOWED_EXTENSIONS = {'csv', 'tsv'}
VALID_ANALYSIS_TYPES = {'instructor_section_reports', 'course_section_analysis_report'}
MAX_CSV_ROWS = 10000
MAX_CSV_COLUMNS = 250
MAX_RESULTS_BYTES = 150 * 1024 * 1024
REPORT_MANIFEST = 'manifest.json'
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


CSRF_SESSION_KEY = '_csrf_token'


def csrf_token():
    token = session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


app.jinja_env.globals['csrf_token'] = csrf_token


@app.before_request
def protect_csrf():
    if request.method != 'POST':
        return None
    expected = session.get(CSRF_SESSION_KEY, '')
    supplied = request.form.get('_csrf_token', '') or request.headers.get('X-CSRF-Token', '')
    if not expected or not supplied or not secrets.compare_digest(expected, supplied):
        audit('csrf_failed')
        return 'Invalid or expired form. Reload the page and try again.', 400
    return None


# ── Security headers ──────────────────────────────────────────────────────────
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options']        = 'DENY'
    response.headers['Referrer-Policy']        = 'no-referrer'
    response.headers['Cache-Control']          = 'no-store'
    response.headers['Cross-Origin-Opener-Policy'] = 'same-origin'
    response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    if IS_PRODUCTION:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Permissions-Policy']     = 'geolocation=(), microphone=(), camera=()'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self'; "
        "font-src 'self'; img-src 'self' data:; base-uri 'none'; "
        "connect-src 'self'; object-src 'none'; frame-src 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    return response


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return exc
    log.error('Unhandled error (%s)', type(exc).__name__)
    return 'An internal error occurred.', 500


@app.errorhandler(413)
def upload_too_large(_exc):
    return 'Upload exceeds the 20 MB limit.', 413


@app.before_request
def _sweep_on_request():
    if request.path != '/health':
        sweep_stale_files()


# ── Password gate ─────────────────────────────────────────────────────────────
# Local mode: single-user run on the operator's own computer (Docker on
# 127.0.0.1), where the computer's own login is the access control. It is
# refused on any production/hosted deployment.
APP_VERSION = '1.0.0'

LOCAL_MODE = os.environ.get('LOCAL_MODE', '').strip().lower() in ('1', 'true', 'yes')
if LOCAL_MODE and IS_PRODUCTION:
    raise RuntimeError('LOCAL_MODE cannot be used in production.')
if LOCAL_MODE:
    # Accept only loopback Host headers, so other websites cannot reach the
    # local app through the browser (DNS rebinding).
    app.config['TRUSTED_HOSTS'] = ['127.0.0.1', 'localhost']

APP_PASSWORD = os.environ.get('APP_PASSWORD', '')
if LOCAL_MODE and not APP_PASSWORD:
    APP_PASSWORD = secrets.token_urlsafe(32)  # internal only; never entered
if IS_PRODUCTION and not APP_PASSWORD:
    raise RuntimeError('APP_PASSWORD must be set in production.')


def parse_authorized_operators(raw=None):
    if raw is None:
        raw = os.environ.get('AUTHORIZED_OPERATORS', '')
    return frozenset(
        part.strip().casefold()
        for part in raw.replace(';', ',').split(',')
        if part.strip()
    )


AUTHORIZED_OPERATORS = parse_authorized_operators()
if LOCAL_MODE:
    AUTHORIZED_OPERATORS = AUTHORIZED_OPERATORS | {'local'}
if IS_PRODUCTION and not AUTHORIZED_OPERATORS:
    raise RuntimeError('AUTHORIZED_OPERATORS must be set in production.')


def credential_version():
    key = str(app.secret_key).encode('utf-8')
    return hmac.new(key, APP_PASSWORD.encode('utf-8'), hashlib.sha256).hexdigest()


def operator_is_authorized(operator):
    if not AUTHORIZED_OPERATORS:
        return not IS_PRODUCTION
    candidate = operator.casefold()
    matched = False
    for name in AUTHORIZED_OPERATORS:
        if secrets.compare_digest(candidate, name):
            matched = True
    return matched


def authenticated_session():
    stored_version = session.get('credential_version', '')
    operator = session.get('operator', '')
    return bool(
        APP_PASSWORD
        and session.get('authenticated')
        and operator
        and operator_is_authorized(operator)
        and stored_version
        and secrets.compare_digest(stored_version, credential_version())
    )


@app.before_request
def local_mode_session():
    """In local mode, treat the computer's user as signed in."""
    if LOCAL_MODE and not authenticated_session():
        session.clear()
        session.permanent = True
        session['authenticated'] = True
        session['operator'] = 'local'
        session['credential_version'] = credential_version()


@app.context_processor
def inject_local_mode():
    return {'local_mode': LOCAL_MODE, 'app_version': APP_VERSION}


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not APP_PASSWORD:
            return 'Application is not configured for access.', 503
        if not authenticated_session():
            session.clear()
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit('5 per 15 minutes', methods=['POST'])
def login():
    if LOCAL_MODE:
        return redirect('/')
    if request.method == 'POST':
        supplied = request.form.get('password', '')
        operator = request.form.get('operator', '').strip()
        if not _OPERATOR_RE.match(operator):
            flash('Enter your UBC CWL username or staff identifier.')
            return render_template('login.html')
        password_ok = bool(APP_PASSWORD) and secrets.compare_digest(supplied, APP_PASSWORD)
        if password_ok and operator_is_authorized(operator):
            session.clear()
            session.permanent = True
            session['authenticated'] = True
            session['operator'] = operator
            session['credential_version'] = credential_version()
            audit('login')
            return redirect('/')
        audit('login_failed', operator=operator)
        flash('Incorrect password or unauthorized identifier.')
    return render_template('login.html')


@app.route('/logout', methods=['POST'])
def logout():
    if authenticated_session():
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


def valid_csv_content(path):
    """Reject empty, binary, oversized-structure, or disguised uploads."""
    try:
        if not 0 < os.path.getsize(path) <= app.config['MAX_CONTENT_LENGTH']:
            return False
        with open(path, 'rb') as uploaded:
            sample = uploaded.read(8192)
        if sample.startswith((b'PK\x03\x04', b'%PDF-', b'\x7fELF', b'MZ')):
            return False
        if b'\x00' in sample:
            return False
        decoded = sample.decode('utf-8-sig')
        if ',' not in decoded:
            return False

        with open(path, encoding='utf-8-sig', newline='') as uploaded:
            reader = csv.reader(uploaded)
            header = next(reader, [])
            if not 2 <= len(header) <= MAX_CSV_COLUMNS:
                return False
            for row_number, row in enumerate(reader, start=1):
                if row_number > MAX_CSV_ROWS or len(row) > MAX_CSV_COLUMNS:
                    return False
        return True
    except (csv.Error, OSError, UnicodeDecodeError):
        return False


def sweep_stale_files():
    """Remove uploads/results older than MAX_FILE_AGE (crash / abandoned-session cleanup)."""
    cutoff = time.time() - MAX_FILE_AGE
    removed = 0
    for folder in (UPLOAD_FOLDER, RESULTS_FOLDER):
        try:
            for entry in os.scandir(folder):
                try:
                    if entry.stat().st_mtime < cutoff:
                        if entry.is_dir():
                            shutil.rmtree(entry.path, ignore_errors=True)
                        else:
                            os.remove(entry.path)
                        if not os.path.exists(entry.path):
                            removed += 1
                except OSError:
                    pass
        except OSError:
            pass
    if removed:
        log.warning('RETENTION removed_entries=%s', removed)
    return removed


def stale_file_janitor():
    """Enforce the retention limit even when no user requests arrive."""
    while True:
        time.sleep(60)
        sweep_stale_files()


if IS_PRODUCTION:
    threading.Thread(
        target=stale_file_janitor,
        name='courseinsights-retention-janitor',
        daemon=True,
    ).start()


def valid_session_id(sid):
    return bool(_UUID_RE.match(sid))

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


def manifest_path(sid):
    return safe_session_path(sid, REPORT_MANIFEST)


def write_report_manifest(sid, records):
    path = manifest_path(sid)
    temporary = f'{path}.tmp'
    with open(temporary, 'w', encoding='utf-8') as manifest:
        json.dump(records, manifest, ensure_ascii=True)
    os.replace(temporary, path)


def load_report_manifest(sid):
    path = manifest_path(sid)
    try:
        with open(path, encoding='utf-8') as manifest:
            records = json.load(manifest)
    except (OSError, ValueError):
        return []
    if not isinstance(records, list):
        return []
    return [
        record for record in records
        if isinstance(record, dict)
        and valid_session_id(str(record.get('id', '')))
        and isinstance(record.get('download_name'), str)
        and os.path.basename(record['download_name']) == record['download_name']
        and '\r' not in record['download_name']
        and '\n' not in record['download_name']
    ]


def _is_blank(series):
    return series.isna() | series.astype(str).str.strip().isin(['', 'nan', 'None'])


def unattributed_responses(analyzer, analysis_type):
    """Count responses placed in an "Unassigned" report (counts only)."""
    df = getattr(analyzer, 'df', None)
    if df is None or len(df) == 0:
        return None
    if analysis_type == 'instructor_section_reports':
        column = 'Facilitator' if 'Facilitator' in df.columns else 'Instructor'
        if column not in df.columns:
            return None
        unassigned = df[column].astype(str).str.strip() == UNASSIGNED_INSTRUCTOR
        reason = 'had no facilitator or instructor'
        where = f'the "{UNASSIGNED_INSTRUCTOR}" report'
        fix = ('To credit them to the right person, make sure every response has the '
               'facilitator question (Q1) answered or the Instructor embedded-data field '
               'filled in Qualtrics, then export again.')
    else:
        unassigned = None
        for column, label in UNASSIGNED_VALUES.items():
            if column in df.columns:
                match = df[column].astype(str).str.strip() == label
                unassigned = match if unassigned is None else unassigned | match
        if unassigned is None:
            return None
        reason = 'had no course number, section or course title'
        where = 'reports labelled "Unassigned"'
        fix = ('To file them under the right section, make sure the CourseNumber, '
               'CourseSectionNumber and CourseTitle embedded-data fields are filled for '
               'every response in Qualtrics, then export again.')
    count = int(unassigned.sum())
    if count == 0:
        return None
    return {'missing': count, 'total': int(len(df)), 'reason': reason,
            'where': where, 'fix': fix}


def prepare_report_manifest(sid, pdf_files):
    folder = safe_session_path(sid)
    records = []
    for download_name in pdf_files:
        report_id = str(uuid.uuid4())
        source = os.path.join(folder, download_name)
        destination = os.path.join(folder, f'{report_id}.pdf')
        os.replace(source, destination)
        records.append({'id': report_id, 'download_name': os.path.basename(download_name)})
    write_report_manifest(sid, records)
    return records


def report_record(sid, report_id):
    for record in load_report_manifest(sid):
        if secrets.compare_digest(record['id'], report_id):
            return record
    return None


def delete_report_record(sid, report_id):
    records = [
        record for record in load_report_manifest(sid)
        if not secrets.compare_digest(record['id'], report_id)
    ]
    if records:
        write_report_manifest(sid, records)
    else:
        delete_session_folder(sid)
        session.pop('result_sid', None)


def owns_result_session(sid):
    owned_sid = session.get('result_sid', '')
    return bool(owned_sid and secrets.compare_digest(owned_sid, sid))


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if not APP_PASSWORD:
        return 'Application is not configured for access.', 503
    if not authenticated_session():
        session.clear()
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
        flash('Please upload a CSV or TSV file exported from Qualtrics.')
        return redirect('/')

    analysis_type = request.form.get('analysis_type', '')
    if analysis_type not in VALID_ANALYSIS_TYPES:
        flash('Invalid analysis type selected.')
        return redirect('/')

    file_path = None
    output_dir = None
    sid = None
    try:
        sid = str(uuid.uuid4())
        session_folder = os.path.join(RESULTS_FOLDER, sid)
        os.makedirs(session_folder, mode=0o700, exist_ok=False)
        session['result_sid'] = sid

        # Store the upload under a random name so instructor/course names in the
        # original filename are never written to disk or logs.
        file_path = os.path.join(UPLOAD_FOLDER, sid + '.csv')
        file.save(file_path)
        try:
            normalize_upload(file_path)
        except IntakeError as exc:
            delete_session_folder(sid)
            session.pop('result_sid', None)
            audit('upload_rejected', analysis_type=analysis_type)
            flash(str(exc))
            return redirect('/')
        if not valid_csv_content(file_path):
            delete_session_folder(sid)
            session.pop('result_sid', None)
            flash('The upload must be a non-empty UTF-8 Qualtrics CSV file.')
            return redirect('/')
        audit('upload', analysis_type=analysis_type, session=sid)

        # Analyzer print() calls can include instructor names; keep them off logs.
        with contextlib.redirect_stdout(io.StringIO()):
            if analysis_type == 'instructor_section_reports':
                output_dir = os.path.join(TMP, 'analysis_pdf_reports', sid)
                analyzer = SurveyAnalysisPDFSystem(file_path, 'facilitator')
                analyzer.output_dir = output_dir
                analyzer.generate_all_pdf_reports()
                move_pdfs(output_dir, session_folder)
            else:
                output_dir = os.path.join(TMP, 'course_section_analysis_reports', sid)
                analyzer = ComprehensiveCourseSectionAnalysis([file_path], filter_sections=None)
                analyzer.base_output_dir = output_dir
                analyzer.generate_all_section_reports()
                move_pdfs(output_dir, session_folder)

        pdf_files = sorted(f for f in os.listdir(session_folder) if f.endswith('.pdf'))
        if not pdf_files:
            delete_session_folder(sid)
            session.pop('result_sid', None)
            flash('No reports were generated. Please check your CSV file format.')
            return redirect('/')
        result_bytes = sum(
            os.path.getsize(os.path.join(session_folder, name))
            for name in pdf_files
        )
        if result_bytes > MAX_RESULTS_BYTES:
            delete_session_folder(sid)
            session.pop('result_sid', None)
            audit('upload_results_too_large', analysis_type=analysis_type,
                  report_count=len(pdf_files))
            flash(f'The {len(pdf_files)} reports from this file are too large to keep on the '
                  'server at once. In Qualtrics, split the export (for example by term) and '
                  'upload each part.')
            return redirect('/')
        report_records = prepare_report_manifest(sid, pdf_files)

        unattributed = unattributed_responses(analyzer, analysis_type)
        audit('reports_generated', analysis_type=analysis_type, session=sid,
              report_count=len(report_records),
              unattributed=unattributed['missing'] if unattributed else 0)
        return render_template('results.html',
                               session_id=sid,
                               reports=report_records,
                               total_files=len(report_records),
                               analysis_type=analysis_type,
                               unattributed=unattributed)

    except Exception:
        log.error('Upload processing failed (%s)', type(sys.exc_info()[1]).__name__)
        audit('upload_failed', analysis_type=analysis_type)
        if sid:
            delete_session_folder(sid)
            if session.get('result_sid') == sid:
                session.pop('result_sid', None)
        flash('Error processing file. Please confirm the CSV is a Qualtrics '
              'label export and try again.')
        return redirect('/')
    finally:
        if output_dir:
            delete_path(output_dir)
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        if sid and not os.path.isdir(safe_session_path(sid)):
            if session.get('result_sid') == sid:
                session.pop('result_sid', None)


@app.route('/download/<sid>/<report_id>')
@login_required
def download_file(sid, report_id):
    if not valid_session_id(sid) or not owns_result_session(sid):
        flash('Invalid request.')
        return redirect('/')
    if request.method == 'HEAD' or not valid_session_id(report_id):
        return 'Method not allowed.', 405
    record = report_record(sid, report_id)
    if not record:
        flash('File not found.')
        return redirect('/')
    file_path = safe_session_path(sid, f'{report_id}.pdf')
    if not file_path or not os.path.isfile(file_path):
        flash('File not found.')
        return redirect('/')
    audit('download', session=sid)

    @after_this_request
    def _delete_after_download(response):
        delete_path(file_path)
        delete_report_record(sid, report_id)
        return response

    return send_file(
        file_path,
        as_attachment=True,
        download_name=record['download_name'],
        mimetype='application/pdf',
    )


@app.route('/download-all/<sid>')
@login_required
def download_all(sid):
    if not valid_session_id(sid) or not owns_result_session(sid):
        flash('Invalid request.')
        return redirect('/')
    if request.method == 'HEAD':
        return 'Method not allowed.', 405
    session_folder = safe_session_path(sid)
    if not session_folder or not os.path.isdir(session_folder):
        flash('Results not found.')
        return redirect('/')
    records = load_report_manifest(sid)
    if not records:
        flash('No reports found.')
        return redirect('/')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for record in records:
            source = os.path.join(session_folder, f"{record['id']}.pdf")
            if os.path.isfile(source):
                zf.write(source, record['download_name'])
    buf.seek(0)
    audit('download_all', session=sid, report_count=len(records))

    @after_this_request
    def _delete_session(response):
        delete_session_folder(sid)
        session.pop('result_sid', None)
        return response

    return send_file(buf,
                     as_attachment=True,
                     download_name='CourseInsights_Reports.zip',
                     mimetype='application/zip')


@app.route('/discard/<sid>', methods=['POST'])
@login_required
def discard_session(sid):
    if valid_session_id(sid) and owns_result_session(sid):
        delete_session_folder(sid)
        session.pop('result_sid', None)
        audit('discard', session=sid)
    return redirect('/')


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(debug=False, host=os.environ.get('HOST', '127.0.0.1'), port=port)

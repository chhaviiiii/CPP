import os as _os
import sys as _sys
_APP_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'courseinsights')
if _APP_DIR not in _sys.path:
    _sys.path.insert(0, _APP_DIR)

import io
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault('APP_PASSWORD', 'test-password')
os.environ.setdefault('SECRET_KEY', 'test-secret-key')

import app as app_module
import pandas as pd
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis
from privacy_controls import (
    MIN_RESPONSE_THRESHOLD,
    apply_disclosure_controls,
    below_threshold,
    sanitize_comment,
    scrub_direct_identifiers,
)
from survey_analyzer import SurveyAnalysisPDFSystem


class DummyAnalyzer:
    def __init__(self, *_args, **_kwargs):
        self.output_dir = None

    def generate_all_pdf_reports(self):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        (Path(self.output_dir) / 'report.pdf').write_bytes(b'%PDF-1.4 test report')


class FailingAnalyzer(DummyAnalyzer):
    def generate_all_pdf_reports(self):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        (Path(self.output_dir) / 'partial.pdf').write_bytes(b'%PDF-1.4 partial')
        raise RuntimeError('simulated parser failure')


class CourseInsightsSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        self.uploads = root / 'uploads'
        self.results = root / 'results'
        self.uploads.mkdir(mode=0o700)
        self.results.mkdir(mode=0o700)
        app_module.TMP = str(root)
        app_module.UPLOAD_FOLDER = str(self.uploads)
        app_module.RESULTS_FOLDER = str(self.results)
        app_module.app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
        app_module.limiter.reset()
        self.original_password = app_module.APP_PASSWORD
        self.original_operators = app_module.AUTHORIZED_OPERATORS
        app_module.APP_PASSWORD = 'test-password'
        app_module.AUTHORIZED_OPERATORS = frozenset({'staff.user'})
        self.client = app_module.app.test_client()

    def tearDown(self):
        app_module.APP_PASSWORD = self.original_password
        app_module.AUTHORIZED_OPERATORS = self.original_operators
        self.tempdir.cleanup()

    def csrf_token(self, path='/'):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="_csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def login(self):
        token = self.csrf_token('/login')
        response = self.client.post(
            '/login',
            data={
                '_csrf_token': token,
                'operator': 'staff.user',
                'password': 'test-password',
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_post_without_csrf_is_rejected(self):
        response = self.client.post(
            '/login',
            data={'operator': 'staff.user', 'password': 'test-password'},
        )
        self.assertEqual(response.status_code, 400)

    def test_login_and_logout_require_valid_csrf(self):
        self.login()
        token = self.csrf_token('/')
        with self.client.session_transaction() as flask_session:
            self.assertTrue(flask_session['authenticated'])
            self.assertEqual(flask_session['operator'], 'staff.user')

        response = self.client.post('/logout', data={'_csrf_token': token})
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as flask_session:
            self.assertNotIn('authenticated', flask_session)

    def test_password_rotation_invalidates_existing_sessions(self):
        self.login()
        with mock.patch.object(app_module, 'APP_PASSWORD', 'rotated-password'):
            response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Access is restricted', response.data)
        with self.client.session_transaction() as flask_session:
            self.assertNotIn('authenticated', flask_session)

    def test_unknown_cwl_is_rejected(self):
        token = self.csrf_token('/login')
        response = self.client.post(
            '/login',
            data={
                '_csrf_token': token,
                'operator': 'unknown.user',
                'password': 'test-password',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'unauthorized identifier', response.data)
        with self.client.session_transaction() as flask_session:
            self.assertNotIn('authenticated', flask_session)

    def test_security_headers_disallow_inline_script_and_style(self):
        response = self.client.get('/')
        csp = response.headers['Content-Security-Policy']
        self.assertNotIn("'unsafe-inline'", csp)
        self.assertIn("default-src 'self'", csp)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')

    def test_upload_and_download_delete_temporary_data(self):
        self.login()
        token = self.csrf_token('/')
        with mock.patch.object(app_module, 'SurveyAnalysisPDFSystem', DummyAnalyzer):
            response = self.client.post(
                '/upload',
                data={
                    '_csrf_token': token,
                    'analysis_type': 'instructor_section_reports',
                    'file': (io.BytesIO(b'ResponseId,Q1,Q2_1\nR_1,Example,Agree\n'), 'survey.csv'),
                },
                content_type='multipart/form-data',
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(self.uploads.iterdir()), [])

        with self.client.session_transaction() as flask_session:
            sid = flask_session['result_sid']
        records = app_module.load_report_manifest(sid)
        self.assertEqual(len(records), 1)
        report_id = records[0]['id']
        report = self.results / sid / f'{report_id}.pdf'
        self.assertTrue(report.exists())
        self.assertNotIn(f'/download/{sid}/report.pdf', response.get_data(as_text=True))

        response = self.client.head(f'/download/{sid}/{report_id}')
        self.assertEqual(response.status_code, 405)
        self.assertTrue(report.exists())

        response = self.client.get(f'/download/{sid}/{report_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn('filename=report.pdf', response.headers['Content-Disposition'])
        response.close()
        self.assertFalse(report.exists())
        self.assertFalse((self.results / sid).exists())
        with self.client.session_transaction() as flask_session:
            self.assertNotIn('result_sid', flask_session)

    def test_binary_disguised_as_csv_is_rejected_and_deleted(self):
        self.login()
        token = self.csrf_token('/')
        response = self.client.post(
            '/upload',
            data={
                '_csrf_token': token,
                'analysis_type': 'instructor_section_reports',
                'file': (io.BytesIO(b'PK\x03\x04not-a-csv'), 'survey.csv'),
            },
            content_type='multipart/form-data',
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.uploads.iterdir()), [])
        self.assertEqual(list(self.results.iterdir()), [])

    def test_oversized_report_set_is_rejected_and_deleted(self):
        self.login()
        token = self.csrf_token('/')
        with (
            mock.patch.object(app_module, 'SurveyAnalysisPDFSystem', DummyAnalyzer),
            mock.patch.object(app_module, 'MAX_RESULTS_BYTES', 0),
        ):
            response = self.client.post(
                '/upload',
                data={
                    '_csrf_token': token,
                    'analysis_type': 'instructor_section_reports',
                    'file': (io.BytesIO(b'ResponseId,Q1,Q2_1\nR_1,Example,Agree\n'), 'survey.csv'),
                },
                content_type='multipart/form-data',
            )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.uploads.iterdir()), [])
        self.assertEqual(list(self.results.iterdir()), [])

    def test_partial_reports_are_deleted_after_analyzer_failure(self):
        self.login()
        token = self.csrf_token('/')
        with mock.patch.object(app_module, 'SurveyAnalysisPDFSystem', FailingAnalyzer):
            response = self.client.post(
                '/upload',
                data={
                    '_csrf_token': token,
                    'analysis_type': 'instructor_section_reports',
                    'file': (io.BytesIO(b'ResponseId,Q1,Q2_1\nR_1,Example,Agree\n'), 'survey.csv'),
                },
                content_type='multipart/form-data',
            )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.uploads.iterdir()), [])
        self.assertEqual(list(self.results.iterdir()), [])
        working_root = Path(app_module.TMP) / 'analysis_pdf_reports'
        self.assertFalse(working_root.exists() and any(working_root.iterdir()))

    def test_authenticated_user_cannot_fetch_another_session(self):
        self.login()
        own_sid = '11111111-1111-4111-8111-111111111111'
        other_sid = '22222222-2222-4222-8222-222222222222'
        other_folder = self.results / other_sid
        other_folder.mkdir()
        (other_folder / 'private.pdf').write_bytes(b'%PDF-1.4 private')
        with self.client.session_transaction() as flask_session:
            flask_session['result_sid'] = own_sid

        response = self.client.get(f'/download/{other_sid}/private.pdf')
        self.assertEqual(response.status_code, 302)
        self.assertTrue((other_folder / 'private.pdf').exists())

    def test_stale_file_sweep_removes_old_results(self):
        old_sid = '33333333-3333-4333-8333-333333333333'
        old_folder = self.results / old_sid
        old_folder.mkdir()
        old_time = time.time() - app_module.MAX_FILE_AGE - 10
        os.utime(old_folder, (old_time, old_time))

        removed = app_module.sweep_stale_files()
        self.assertEqual(removed, 1)
        self.assertFalse(old_folder.exists())

    def test_comment_redaction_is_markup_safe_and_idempotent(self):
        value = (
            '<img src="file:///etc/passwd"> call 604-555-1234 or '
            'a@ubc.ca 12345678 from 192.0.2.10'
        )
        sanitized = sanitize_comment(value)
        self.assertNotIn('<img', sanitized)
        self.assertIn('&lt;img', sanitized)
        self.assertNotIn('604-555-1234', sanitized)
        self.assertNotIn('a@ubc.ca', sanitized)
        self.assertNotIn('12345678', sanitized)
        self.assertNotIn('192.0.2.10', sanitized)
        self.assertEqual(sanitize_comment(sanitized), sanitized)

    def test_unneeded_qualtrics_identifiers_are_removed_in_memory(self):
        frame = pd.DataFrame(
            {
                'ResponseId': ['R_private'],
                'RecipientFirstName': ['Student'],
                'RecipientLastName': ['Name'],
                'RecipientEmail': ['student@example.com'],
                'IPAddress': ['192.0.2.10'],
                'Q10': ['student@example.com'],
                'Q16': ['Call 604-555-1234'],
            }
        )
        cleaned = scrub_direct_identifiers(frame)
        for column in (
            'ResponseId',
            'RecipientFirstName',
            'RecipientLastName',
            'RecipientEmail',
            'IPAddress',
        ):
            self.assertEqual(cleaned.at[0, column], '')
        self.assertEqual(cleaned.at[0, 'Q10'], '[redacted-email]')
        self.assertEqual(cleaned.at[0, 'Q16'], 'Call [redacted-phone]')

    def test_privacy_threshold_cannot_be_lower_than_five(self):
        self.assertGreaterEqual(MIN_RESPONSE_THRESHOLD, 5)
        self.assertTrue(below_threshold(4))
        self.assertFalse(below_threshold(5))

    def test_sparse_text_and_demographic_cells_are_suppressed(self):
        analysis = {
            'responses': {
                'Q2': {
                    'type': 'text',
                    'count': 4,
                    'responses': ['a', 'b', 'c', 'd'],
                },
                'Q12': {
                    'type': 'categorical',
                    'count': 10,
                    'distribution': {'Full time': 6, 'Other': 4},
                    'percentages': {'Full time': 60, 'Other': 40},
                    'most_common': [('Full time', 6), ('Other', 4)],
                },
                'Q1_1': {
                    'type': 'categorical',
                    'count': 5,
                    'distribution': {'Agree': 4, 'Disagree': 1},
                },
            }
        }
        apply_disclosure_controls(analysis, demographic_codes={'Q12'})
        self.assertEqual(analysis['responses']['Q2']['responses'], [])
        self.assertEqual(analysis['responses']['Q12']['distribution'], {})
        self.assertEqual(
            analysis['responses']['Q1_1']['distribution'],
            {'Agree': 4, 'Disagree': 1},
        )

    def test_generated_filename_components_cannot_traverse_directories(self):
        survey = SurveyAnalysisPDFSystem.__new__(SurveyAnalysisPDFSystem)
        survey_name = survey.create_descriptive_filename(
            {
                'group_name': '../../instructor',
                'course_numbers': ['../../etc'],
                'section_numbers': ['../01'],
                'course_codes': [],
                'courses': ['Unsafe / Course'],
                'start_dates': [],
                'end_dates': [],
            }
        )
        self.assertNotIn('/', survey_name)
        self.assertNotIn('..', survey_name)

        section = ComprehensiveCourseSectionAnalysis.__new__(ComprehensiveCourseSectionAnalysis)
        self.assertEqual(section.sanitize_filename('../../etc/passwd'), 'etc_passwd')


if __name__ == '__main__':
    unittest.main()

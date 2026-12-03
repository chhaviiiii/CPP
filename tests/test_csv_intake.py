"""Uploads in different export formats are normalized or clearly refused."""
import os as _os
import sys as _sys
_APP_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'courseinsights')
if _APP_DIR not in _sys.path:
    _sys.path.insert(0, _APP_DIR)

import csv
import io
import os
import tempfile
import unittest

from csv_intake import (
    IntakeError, NO_QUESTION_IDS, NOT_A_CSV, NUMERIC_EXPORT, NO_RESPONSES,
    normalize_upload,
)

HEADER = ['StartDate', 'ResponseId', 'Status', 'RecipientEmail', 'IPAddress',
          'LocationLatitude', 'Q1', 'Q2_1', 'Q2_2', 'Q5',
          'CourseTitle', 'CourseNumber', 'CourseSectionNumber']
LABELS = ['Start Date', 'Response ID', 'Response Type', 'Recipient Email', 'IP Address',
          'Location Latitude', 'Course Facilitator', 'Explained requirements',
          'Motivated learning', 'Comments', 'CourseTitle', 'CourseNumber',
          'CourseSectionNumber']
IMPORT = ['{"ImportId":"%s"}' % h for h in HEADER]
DATA = [
    ['2026-05-01 10:00:00', 'R_1', 'IP Address', 'a@example.com', '192.0.2.1', '49.26',
     'Sample A', 'Agree', 'Strongly agree', 'Très bien — merci', 'Intro', '0101', '0101-001'],
    ['2026-05-02 10:00:00', 'R_2', 'IP Address', '', '192.0.2.2', '49.27',
     'Sample B', 'Disagree', 'Agree', 'Good pace', 'Intro', '0101', '0101-002'],
    ['2026-05-03 10:00:00', 'R_3', 'Survey Preview', '', '', '',
     'Sample A', 'Agree', 'Agree', 'staff test', 'Intro', '0101', '0101-001'],
]


def encode(rows, delimiter=',', encoding='utf-8'):
    buf = io.StringIO()
    csv.writer(buf, delimiter=delimiter, lineterminator='\r\n').writerows(rows)
    return buf.getvalue().encode(encoding)


class IntakeTests(unittest.TestCase):
    def normalize(self, data):
        fd, path = tempfile.mkstemp(suffix='.csv')
        os.close(fd)
        self.addCleanup(os.remove, path)
        with open(path, 'wb') as fh:
            fh.write(data)
        normalize_upload(path)
        with open(path, encoding='utf-8', newline='') as fh:
            return list(csv.reader(fh))

    def assert_clean(self, rows):
        header = rows[0]
        self.assertEqual(header[:2], ['StartDate', 'ResponseId'])
        for column in ('RecipientEmail', 'IPAddress', 'LocationLatitude'):
            self.assertNotIn(column, header)
        body = [r for r in rows if r[1].startswith('R_')]
        self.assertEqual([r[1] for r in body], ['R_1', 'R_2'])  # preview dropped
        comment = body[0][header.index('Q5')]
        self.assertEqual(comment, 'Très bien — merci')
        self.assertEqual(body[0][header.index('CourseNumber')], '0101')

    def test_qualtrics_formats_are_normalized(self):
        full = [HEADER, LABELS, IMPORT] + DATA
        cases = {
            'utf-8': encode(full),
            'utf-8 bom': encode(full, encoding='utf-8-sig'),
            'utf-16 tab': encode(full, '\t', 'utf-16'),
            'windows-1252 semicolon': encode(full, ';', 'cp1252'),
            'one header row': encode([HEADER] + DATA),
            'blank rows': encode(full + [[''] * len(HEADER)] * 2),
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.assert_clean(self.normalize(data))

    def test_missing_course_columns_get_placeholders(self):
        keep = [i for i, h in enumerate(HEADER) if not h.startswith('Course')]
        rows = self.normalize(encode([[r[i] for i in keep] for r in [HEADER] + DATA]))
        header = rows[0]
        self.assertIn('CourseSectionNumber', header)
        self.assertEqual(rows[1][header.index('CourseSectionNumber')], 'All sections')

    def test_alias_does_not_duplicate_an_existing_column(self):
        header = HEADER + ['Course Title']
        rows = self.normalize(encode([header] + [r + ['Legacy title'] for r in DATA]))
        self.assertEqual(rows[0].count('CourseTitle'), 1)
        self.assertIn('Course Title', rows[0])

    def test_responses_without_instructor_or_course_are_labelled(self):
        data = [list(r) for r in DATA]
        data[0][HEADER.index('Q1')] = ''
        data[1][HEADER.index('CourseSectionNumber')] = ''
        rows = self.normalize(encode([HEADER] + data))
        header = rows[0]
        self.assertNotIn('Instructor', header)  # Q1 holds the facilitator here
        self.assertEqual(rows[1][header.index('Q1')], 'Unassigned instructor')
        self.assertEqual(rows[2][header.index('Q1')], 'Sample B')
        self.assertEqual(rows[2][header.index('CourseSectionNumber')], 'Unassigned section')

    def test_instructor_column_is_labelled_when_q1_is_a_rating(self):
        header = ['ResponseId', 'Q1_1', 'Instructor', 'CourseTitle', 'CourseNumber',
                  'CourseSectionNumber']
        data = [['R_1', 'Agree', '', 'Intro', '0101', '0101-001'],
                ['R_2', 'Agree', 'Sample C', 'Intro', '0101', '0101-001']]
        rows = self.normalize(encode([header] + data))
        i = rows[0].index('Instructor')
        self.assertEqual([r[i] for r in rows[1:]], ['Unassigned instructor', 'Sample C'])

    def test_missing_response_id_is_generated(self):
        keep = [i for i, h in enumerate(HEADER) if h != 'ResponseId']
        rows = self.normalize(encode([[r[i] for i in keep] for r in [HEADER] + DATA]))
        ids = [r[rows[0].index('ResponseId')] for r in rows[1:]]
        self.assertEqual(len(set(ids)), 2)

    def test_numeric_values_export_is_refused(self):
        numeric = [r[:7] + ['4', '5'] + r[9:] for r in DATA]
        with self.assertRaisesRegex(IntakeError, 'choice text'):
            self.normalize(encode([HEADER, LABELS, IMPORT] + numeric))
        self.assertIn('choice text', NUMERIC_EXPORT)

    def test_question_text_header_is_refused(self):
        with self.assertRaises(IntakeError) as ctx:
            self.normalize(encode([LABELS] + DATA))
        self.assertEqual(str(ctx.exception), NO_QUESTION_IDS)

    def test_non_csv_and_empty_files_are_refused(self):
        for data, message in ((b'%PDF-1.7', NOT_A_CSV), (b'PK\x03\x04zip', NOT_A_CSV),
                              (b'', NO_RESPONSES), (encode([HEADER]), NO_RESPONSES)):
            with self.subTest(message=message), self.assertRaises(IntakeError) as ctx:
                self.normalize(data)
            self.assertEqual(str(ctx.exception), message)


if __name__ == '__main__':
    unittest.main()

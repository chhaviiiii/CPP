"""Responses that cannot be placed in a report are counted and explained."""
import os
import types
import unittest

os.environ.setdefault('APP_PASSWORD', 'test-password')
os.environ.setdefault('SECRET_KEY', 'test-secret-key')

import pandas as pd  # noqa: E402

import app as app_module  # noqa: E402


def analyzer(**columns):
    return types.SimpleNamespace(df=pd.DataFrame(columns))


class UnattributedTests(unittest.TestCase):
    def test_instructor_reports_count_missing_facilitators(self):
        note = app_module.unattributed_responses(
            analyzer(Facilitator=['A', '', None, 'B', '  ']), 'instructor_section_reports')
        self.assertEqual((note['missing'], note['total']), (3, 5))
        self.assertIn('Q1', note['fix'])

    def test_section_reports_count_missing_course_fields(self):
        note = app_module.unattributed_responses(
            analyzer(CourseNumber=['0101', '', '0102'],
                     CourseSectionNumber=['0101-001', '0101-002', None],
                     CourseTitle=['Intro', 'Intro', 'Data']),
            'course_section_analysis_report')
        self.assertEqual((note['missing'], note['total']), (2, 3))

    def test_no_note_when_everything_is_attributed(self):
        self.assertIsNone(app_module.unattributed_responses(
            analyzer(Facilitator=['A', 'B']), 'instructor_section_reports'))
        self.assertIsNone(app_module.unattributed_responses(
            types.SimpleNamespace(df=None), 'instructor_section_reports'))


if __name__ == '__main__':
    unittest.main()

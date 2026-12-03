"""Responses that cannot be placed in a report are counted and explained."""
import os as _os
import sys as _sys
_APP_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'courseinsights')
if _APP_DIR not in _sys.path:
    _sys.path.insert(0, _APP_DIR)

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
    def test_instructor_reports_count_unassigned(self):
        note = app_module.unattributed_responses(
            analyzer(Facilitator=['A', 'Unassigned instructor', 'B', 'Unassigned instructor']),
            'instructor_section_reports')
        self.assertEqual((note['missing'], note['total']), (2, 4))
        self.assertIn('Unassigned instructor', note['where'])

    def test_section_reports_count_unassigned(self):
        note = app_module.unattributed_responses(
            analyzer(CourseNumber=['0101', 'Unassigned', '0102'],
                     CourseSectionNumber=['0101-001', 'Unassigned section', 'Unassigned section'],
                     CourseTitle=['Intro', 'Unassigned course', 'Data']),
            'course_section_analysis_report')
        self.assertEqual((note['missing'], note['total']), (2, 3))

    def test_no_note_when_everything_is_assigned(self):
        self.assertIsNone(app_module.unattributed_responses(
            analyzer(Facilitator=['A', 'B']), 'instructor_section_reports'))
        self.assertIsNone(app_module.unattributed_responses(
            types.SimpleNamespace(df=None), 'instructor_section_reports'))


if __name__ == '__main__':
    unittest.main()

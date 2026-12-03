"""Multi-select answers are split into options; commas inside options are kept."""
import os as _os
import sys as _sys
_APP_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'courseinsights')
if _APP_DIR not in _sys.path:
    _sys.path.insert(0, _APP_DIR)

import unittest

from csv_intake import count_answers, single_options

PROFESSIONAL = 'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)'


class MultiSelectTests(unittest.TestCase):
    def test_combinations_are_split_and_counted_per_respondent(self):
        answers = ['Too easy', 'Too difficult', 'The right level',
                   'Too difficult,The right level', 'Other, please comment:',
                   'The right level,Other, please comment:', '']
        options = single_options(answers)
        self.assertNotIn('Too difficult,The right level', options)
        self.assertIn('Other, please comment:', options)
        counts = count_answers(answers, options)
        self.assertEqual(counts, {'Too easy': 1, 'Too difficult': 2, 'The right level': 3,
                                  'Other, please comment:': 2})

    def test_single_option_containing_commas_is_not_split(self):
        answers = [PROFESSIONAL, 'PhD', PROFESSIONAL]
        counts = count_answers(answers, single_options(answers))
        self.assertEqual(counts, {PROFESSIONAL: 2, 'PhD': 1})

    def test_unknown_combination_is_kept_whole(self):
        # "Unemployed" never appears alone, so the cell cannot be split safely.
        answers = ['Self-employed', 'Self-employed,Unemployed']
        counts = count_answers(answers, single_options(answers))
        self.assertEqual(counts, {'Self-employed': 1, 'Self-employed,Unemployed': 1})

    def test_repeated_option_counts_once_per_respondent(self):
        answers = ['A', 'B', 'A,A,B']
        counts = count_answers(answers, single_options(answers))
        self.assertEqual(counts, {'A': 2, 'B': 2})


if __name__ == '__main__':
    unittest.main()

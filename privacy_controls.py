"""
Privacy controls applied during CourseInsights report generation.

These settings implement the small-n suppression and identifier-minimization
rules required for UBC course-evaluation reporting.
"""
import os
import re

# Suppress free-text comments and demographic breakdowns below this count.
# Override with MIN_RESPONSE_THRESHOLD if the program agrees a different floor.
MIN_RESPONSE_THRESHOLD = int(os.environ.get('MIN_RESPONSE_THRESHOLD', '5'))

_EMAIL_RE = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
)
_PHONE_RE = re.compile(
    r'\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b'
)
_STUDENT_NUM_RE = re.compile(r'\b\d{8}\b')

# Column names that typically hold direct contact identifiers.
_IDENTIFIER_HINTS = (
    'email',
    'e-mail',
    'e mail',
    'student number',
    'student_id',
    'studentid',
    'leave your email',
    'contact you',
    'phone',
)


def below_threshold(n):
    try:
        return int(n) < MIN_RESPONSE_THRESHOLD
    except (TypeError, ValueError):
        return True


def suppression_notice(n):
    return (
        f"Free-text comments and demographic breakdowns are withheld because "
        f"this report is based on {n} response(s), which is below the minimum "
        f"reporting threshold of {MIN_RESPONSE_THRESHOLD}."
    )


def sanitize_comment(text):
    """Redact emails, phone numbers, and 8-digit identifiers from free text."""
    if text is None:
        return ''
    s = str(text)
    s = _EMAIL_RE.sub('[redacted-email]', s)
    s = _PHONE_RE.sub('[redacted-phone]', s)
    s = _STUDENT_NUM_RE.sub('[redacted-id]', s)
    return s


def _looks_like_identifier_column(name):
    lowered = str(name).lower()
    return any(hint in lowered for hint in _IDENTIFIER_HINTS)


def _cell_has_direct_identifier(value):
    if value is None:
        return False
    text = str(value)
    return bool(_EMAIL_RE.search(text) or _PHONE_RE.search(text))


def scrub_direct_identifiers(df):
    """
    Replace direct identifiers before reports are generated.

    Email / phone columns become a yes/no flag so reports can still show
    "N respondents provided contact information" without retaining the
    underlying address. Emails and phones that appear in any other cell
    (including comments) are redacted in place.
    """
    if df is None or getattr(df, 'empty', True):
        return df

    for col in list(df.columns):
        if _looks_like_identifier_column(col):
            df[col] = df[col].apply(
                lambda v: 'Provided' if _cell_has_direct_identifier(v) else ''
            )
        else:
            df[col] = df[col].apply(
                lambda v: sanitize_comment(v) if isinstance(v, str) else v
            )
    return df

"""
Privacy controls applied during CourseInsights report generation.

These settings implement the small-n suppression and identifier-minimization
rules required for UBC course-evaluation reporting.
"""
import html
import os
import re

# Suppress free-text comments and demographic breakdowns below this count.
# The environment may raise the threshold but cannot weaken the privacy floor.
try:
    MIN_RESPONSE_THRESHOLD = max(5, int(os.environ.get('MIN_RESPONSE_THRESHOLD', '5')))
except ValueError:
    MIN_RESPONSE_THRESHOLD = 5

_EMAIL_RE = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
)
_PHONE_RE = re.compile(
    r'\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b'
)
_STUDENT_NUM_RE = re.compile(r'\b\d{8}\b')
_IPV4_RE = re.compile(
    r'\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}'
    r'(?:25[0-5]|2[0-4]\d|1?\d?\d)\b'
)

# Standard Qualtrics metadata that is not needed for report generation.
_DROP_IDENTIFIER_COLUMN_KEYS = {
    'responseid',
    'recipientfirstname',
    'recipientlastname',
    'recipientemail',
    'externalreference',
    'ipaddress',
    'locationlatitude',
    'locationlongitude',
}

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


def disclosure_suppression_notice():
    return (
        "This free-text or demographic breakdown is withheld because its "
        "response/cell counts do not meet the minimum privacy threshold."
    )


def sanitize_comment(text):
    """Redact direct identifiers and neutralize ReportLab markup in user text."""
    if text is None:
        return ''
    # Unescape first so repeated calls are idempotent and encoded markup cannot
    # become active when ReportLab parses Paragraph content.
    s = html.unescape(str(text))
    s = _EMAIL_RE.sub('[redacted-email]', s)
    s = _PHONE_RE.sub('[redacted-phone]', s)
    s = _STUDENT_NUM_RE.sub('[redacted-id]', s)
    s = _IPV4_RE.sub('[redacted-ip]', s)
    return html.escape(s, quote=True)


def apply_disclosure_controls(analysis, demographic_codes=()):
    """Mutate analyzed response blocks to remove sparse free text/small cells."""
    demographic_codes = set(demographic_codes)
    for code, data in analysis.get('responses', {}).items():
        if not isinstance(data, dict):
            continue

        if data.get('type') == 'text':
            values = [
                value for value in data.get('responses', [])
                if str(value).strip()
                and str(value).strip().lower() not in {
                    'na', 'n/a', 'none', 'nan', '(no response)', 'no response'
                }
            ]
            if below_threshold(len(values)):
                data['responses'] = []
                data['privacy_suppressed'] = True

        base_code = str(code).split('_TEXT', 1)[0]
        if base_code not in demographic_codes:
            continue

        distribution = data.get('distribution', {})
        nonzero_counts = [
            int(count) for count in distribution.values()
            if isinstance(count, (int, float)) and count > 0
        ]
        try:
            count = int(data.get('count', 0))
        except (TypeError, ValueError):
            count = 0
        if below_threshold(count) or any(below_threshold(cell) for cell in nonzero_counts):
            data['distribution'] = {}
            data['percentages'] = {}
            data['most_common'] = []
            data['privacy_suppressed'] = True

    return analysis


def _looks_like_identifier_column(name):
    lowered = str(name).lower()
    return any(hint in lowered for hint in _IDENTIFIER_HINTS)


def _identifier_column_key(name):
    return re.sub(r'[^a-z0-9]', '', str(name).lower())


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
        if _identifier_column_key(col) in _DROP_IDENTIFIER_COLUMN_KEYS:
            df[col] = ''
        elif _looks_like_identifier_column(col):
            df[col] = df[col].apply(
                lambda v: 'Provided' if _cell_has_direct_identifier(v) else ''
            )
        else:
            df[col] = df[col].apply(
                lambda v: sanitize_comment(v) if isinstance(v, str) else v
            )
    return df

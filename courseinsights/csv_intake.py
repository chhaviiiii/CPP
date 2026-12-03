"""Normalize an uploaded survey CSV before analysis.

Staff upload exports produced in different ways: straight from Qualtrics, or
re-saved in Excel on Windows or macOS. This module rewrites any of those into
one form the analyzers understand: UTF-8, comma-separated, Qualtrics question
IDs in the first row, and the course columns present.

Files that cannot be read reliably are refused with an IntakeError whose
message tells the user how to re-export. Guessing would risk reports that look
right but are wrong, which is worse than an error.
"""

import csv
import io
import re

MAX_ROWS = 10000
MAX_COLUMNS = 250

_BINARY_SIGNATURES = (b'PK\x03\x04', b'%PDF-', b'\x7fELF', b'MZ', b'\xd0\xcf\x11\xe0')
_QUESTION_ID = re.compile(r'^Q(?:ID)?\d+(?:_\d+)*(?:_TEXT)?$', re.IGNORECASE)
_MATRIX_ID = re.compile(r'^Q\d+_\d+$', re.IGNORECASE)

# Qualtrics shows these labels instead of IDs when an export keeps only the
# question-text header row. Metadata and course columns are safe to map by name.
_HEADER_ALIASES = {
    'start date': 'StartDate', 'startdate': 'StartDate',
    'end date': 'EndDate', 'enddate': 'EndDate',
    'response type': 'Status', 'status': 'Status',
    'progress': 'Progress',
    'duration (in seconds)': 'Duration (in seconds)',
    'finished': 'Finished',
    'recorded date': 'RecordedDate', 'recordeddate': 'RecordedDate',
    'response id': 'ResponseId', 'responseid': 'ResponseId',
    'distribution channel': 'DistributionChannel',
    'user language': 'UserLanguage',
    'course title': 'CourseTitle', 'coursetitle': 'CourseTitle', 'course name': 'CourseTitle',
    'course number': 'CourseNumber', 'coursenumber': 'CourseNumber', 'course code': 'CourseNumber',
    'course section number': 'CourseSectionNumber', 'coursesectionnumber': 'CourseSectionNumber',
    'section number': 'CourseSectionNumber', 'section': 'CourseSectionNumber',
}

# Qualtrics contact and location fields. They are never needed for a report,
# so they are deleted before the file is analyzed or kept on disk.
_DIRECT_IDENTIFIER_COLUMNS = {
    'recipientlastname', 'recipientfirstname', 'recipientemail', 'ipaddress',
    'locationlatitude', 'locationlongitude', 'externalreference',
    'externaldatareference',
}

# Responses Qualtrics records that did not come from a student.
_NON_RESPONSE_STATUSES = {'survey preview', 'survey test', 'spam'}

# Labels for responses that are missing who taught them or which course they
# belong to. Such responses still get a report, under these names, rather than
# being left out.
UNASSIGNED_INSTRUCTOR = 'Unassigned instructor'
UNASSIGNED_VALUES = {
    'CourseTitle': 'Unassigned course',
    'CourseNumber': 'Unassigned',
    'CourseSectionNumber': 'Unassigned section',
}
# Rating answers are compared to fixed column labels in the reports, so give
# each answer one spelling regardless of case or wording variant.
_SCALE_ANSWERS = {
    'strongly disagree': 'Strongly Disagree',
    'disagree': 'Disagree',
    'neutral': 'Neutral',
    'neither agree nor disagree': 'Neutral',
    'agree': 'Agree',
    'strongly agree': 'Strongly Agree',
    'not at all useful': 'Not useful at all',
    'not useful at all': 'Not useful at all',
    'not very useful': 'Not very useful',
    'somewhat useful': 'Somewhat useful',
    'very useful': 'Very useful',
}
_LIKERT_WORDS = ('agree', 'disagree', 'neutral', 'useful', 'satisfied')

_COURSE_PLACEHOLDERS = {
    'CourseTitle': 'Untitled course',
    'CourseNumber': 'Course',
    'CourseSectionNumber': 'All sections',
}


class IntakeError(ValueError):
    """The upload cannot be analyzed; the message is safe to show the user."""


NOT_A_CSV = ('This file is not a CSV. In Qualtrics use Data & Analysis → '
             'Export & Import → Export Data → CSV.')
NO_QUESTION_IDS = (
    'This CSV has no Qualtrics question IDs (Q1, Q2_1, …) in its first row, so '
    'answers cannot be matched to questions reliably. Export it again from '
    'Qualtrics without deleting any header rows.'
)
NUMERIC_EXPORT = (
    'This CSV contains answer codes (1, 2, 3 …) instead of answer text, which '
    'would produce incorrect reports. In Qualtrics, export again with '
    '"Use choice text" selected instead of "Use numeric values".'
)
NO_RESPONSES = 'This CSV has no survey responses.'
TOO_LARGE = (f'This CSV is too large to process (limit {MAX_ROWS:,} responses and '
             f'{MAX_COLUMNS} columns).')


def _decode(raw):
    if not raw.strip():
        raise IntakeError(NO_RESPONSES)
    if raw.startswith(_BINARY_SIGNATURES):
        raise IntakeError(NOT_A_CSV)
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        try:
            return raw.decode('utf-16')
        except UnicodeDecodeError as exc:
            raise IntakeError(NOT_A_CSV) from exc
    if b'\x00' in raw[:8192]:
        raise IntakeError(NOT_A_CSV)
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode('cp1252')  # Excel "Save as CSV" on Windows
    except UnicodeDecodeError:
        return raw.decode('latin-1')


def _detect_delimiter(text):
    sample = '\n'.join(text.splitlines()[:20])
    try:
        return csv.Sniffer().sniff(sample, delimiters=',;\t|').delimiter
    except csv.Error:
        return ','


def _is_blank(row):
    return not any(cell.strip() for cell in row)


def _trim_empty_columns(rows):
    """Drop trailing columns with no header and no values (Excel leftovers)."""
    width = max(len(r) for r in rows)
    rows = [r + [''] * (width - len(r)) for r in rows]
    keep = [i for i in range(width)
            if rows[0][i].strip() or any(r[i].strip() for r in rows[1:])]
    return [[r[i] for i in keep] for r in rows]


def _canonical_header(header):
    names = [cell.strip().strip('"').strip() for cell in header]
    present = set(names)
    out = []
    for name in names:
        alias = _HEADER_ALIASES.get(name.lower(), name)
        # Only rename when the export lacks that column; Qualtrics files can carry
        # both "CourseTitle" and "Course Title", and duplicates confuse analysis.
        out.append(alias if alias == name or alias not in present else name)
        present.add(out[-1])
    return out


def _check_choice_text(header, body):
    """Refuse numeric-values exports: rating grids would all be digits."""
    grid = [i for i, name in enumerate(header) if _MATRIX_ID.match(name)]
    if not grid:
        return
    values = [row[i].strip() for row in body for i in grid
              if i < len(row) and row[i].strip()]
    if values and sum(v.isdigit() for v in values) / len(values) > 0.9:
        raise IntakeError(NUMERIC_EXPORT)


def _response_rows(body, header):
    """Skip Qualtrics' second and third header rows (question text, ImportId)."""
    index = {name: i for i, name in enumerate(header)}
    start = 0
    for row in body[:3]:
        joined = ' '.join(row)
        is_import_ids = '{"ImportId"' in joined or "{'ImportId'" in joined
        is_label_row = all(
            row[i].strip() in ('', name) or _HEADER_ALIASES.get(row[i].strip().lower()) == name
            for name, i in index.items()
            if name in ('ResponseId', 'StartDate', 'CourseTitle') and i < len(row)
        ) and any(name in index for name in ('ResponseId', 'StartDate', 'CourseTitle'))
        if is_import_ids or is_label_row:
            start += 1
        else:
            break
    return body[:start], body[start:]


def _standardize_scale_answers(header, body):
    for i, name in enumerate(header):
        if _MATRIX_ID.match(name):
            for row in body:
                key = ' '.join(row[i].split()).lower()
                if key in _SCALE_ANSWERS:
                    row[i] = _SCALE_ANSWERS[key]


def _drop_unanswered(header, body):
    """Remove responses that answered no question (e.g. opened and closed).

    They add nothing to a report but would count toward the minimum group size
    that decides whether comments and demographics are shown.
    """
    facilitator_q1 = _q1_is_facilitator(header, body)
    answer_cols = [i for i, name in enumerate(header)
                   if _QUESTION_ID.match(name) and not (facilitator_q1 and name == 'Q1')]
    if not answer_cols:
        return body
    return [r for r in body if any(r[i].strip() for i in answer_cols)]


def _q1_is_facilitator(header, body):
    """Q1 holds the facilitator in some templates; elsewhere it is a rating."""
    if 'Q1' not in header:
        return False
    i = header.index('Q1')
    values = [r[i].strip().lower() for r in body if r[i].strip()][:20]
    return bool(values) and not any(w in v for v in values for w in _LIKERT_WORDS)


def _label_unassigned(header, extra_headers, body):
    """Give responses with no instructor or course details a labelled group."""
    for column, label in UNASSIGNED_VALUES.items():
        i = header.index(column)
        for row in body:
            if not row[i].strip():
                row[i] = label

    instructor = header.index('Instructor') if 'Instructor' in header else None
    if _q1_is_facilitator(header, body):
        # Templates where Q1 is the facilitator: the analyzers read Q1 (falling
        # back to an Instructor column), so label the gap in Q1 itself.
        q1 = header.index('Q1')
        for row in body:
            if not row[q1].strip() and (instructor is None or not row[instructor].strip()):
                row[q1] = UNASSIGNED_INSTRUCTOR
        return header, extra_headers, body

    if instructor is None:
        header.append('Instructor')
        extra_headers = [r + ['Instructor'] for r in extra_headers]
        body = [r + [''] for r in body]
        instructor = len(header) - 1
    for row in body:
        if not row[instructor].strip():
            row[instructor] = UNASSIGNED_INSTRUCTOR
    return header, extra_headers, body


def normalize_upload(path):
    """Rewrite the CSV at ``path`` in place in the form the analyzers expect."""
    with open(path, 'rb') as fh:
        raw = fh.read()
    text = _decode(raw)
    delimiter = _detect_delimiter(text)
    try:
        rows = list(csv.reader(io.StringIO(text, newline=''), delimiter=delimiter))
    except csv.Error as exc:
        raise IntakeError(NOT_A_CSV) from exc

    rows = [r for r in rows if not _is_blank(r)]
    if len(rows) < 2:
        raise IntakeError(NO_RESPONSES)
    if len(rows) > MAX_ROWS + 3 or max(len(r) for r in rows) > MAX_COLUMNS:
        raise IntakeError(TOO_LARGE)
    rows = _trim_empty_columns(rows)
    if len(rows[0]) < 2:
        raise IntakeError(NOT_A_CSV)

    header = _canonical_header(rows[0])
    if not any(_QUESTION_ID.match(name) for name in header):
        raise IntakeError(NO_QUESTION_IDS)

    keep = [i for i, name in enumerate(header)
            if re.sub(r'[^a-z]', '', name.lower()) not in _DIRECT_IDENTIFIER_COLUMNS]
    header = [header[i] for i in keep]
    rows = [header] + [[r[i] for i in keep] for r in rows[1:]]

    extra_headers, body = _response_rows(rows[1:], header)
    if 'Status' in header:
        status = header.index('Status')
        body = [r for r in body
                if r[status].strip().lower() not in _NON_RESPONSE_STATUSES]
    if not body:
        raise IntakeError(NO_RESPONSES)
    _check_choice_text(header, body)
    body = _drop_unanswered(header, body)
    if not body:
        raise IntakeError(NO_RESPONSES)
    _standardize_scale_answers(header, body)

    if 'ResponseId' not in header:
        header.append('ResponseId')
        extra_headers = [r + ['Response ID'] for r in extra_headers]
        body = [r + [f'R_ROW{n:05d}'] for n, r in enumerate(body, start=1)]
    for column, placeholder in _COURSE_PLACEHOLDERS.items():
        if column not in header:
            header.append(column)
            extra_headers = [r + [column] for r in extra_headers]
            body = [r + [placeholder] for r in body]

    header, extra_headers, body = _label_unassigned(header, extra_headers, body)

    with open(path, 'w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(extra_headers)
        writer.writerows(body)


# ── Multi-select answers ──────────────────────────────────────────────────────
# Qualtrics stores "select all that apply" answers in one cell, joined with
# commas ("Too difficult,The right level"). Some single options contain commas
# themselves ("Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)"),
# so a cell is only split when every part is an option someone chose on its own.

def _partition(value, options):
    """Split ``value`` at commas into parts that are all in ``options``, or None."""
    segments = value.split(',')
    n = len(segments)
    best = [None] * (n + 1)
    best[0] = []
    for end in range(1, n + 1):
        for start in range(end):
            if best[start] is None:
                continue
            part = ','.join(segments[start:end]).strip()
            if part in options:
                best[end] = best[start] + [part]
                break
    return best[n]


def single_options(values):
    """Answers that are options in their own right (not a combination of others)."""
    seen = {str(v).strip() for v in values if str(v).strip() and str(v) != 'nan'}
    singles = set()
    for value in seen:
        parts = _partition(value, seen - {value}) if ',' in value else None
        if not parts or len(parts) < 2:
            singles.add(value)
    return singles


def count_answers(responses, options):
    """Count how many respondents chose each option, splitting multi-select cells."""
    from collections import Counter
    counts = Counter()
    for response in responses:
        text = str(response).strip()
        if not text or text == 'nan':
            continue
        parts = _partition(text, options) if ',' in text and text not in options else None
        for part in dict.fromkeys(parts or [text]):
            counts[part] += 1
    return counts

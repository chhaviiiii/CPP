# Samples

Everything in this folder is **synthetic**. No row comes from a real survey,
and every name, course and comment was made up by `generate_samples.py`.

| File | What it is |
|------|------------|
| `sample_qualtrics_export.csv` | A Qualtrics-style label export (3 header rows, Q1–Q24, course columns), 56 responses across 5 sections. Upload it on the site to try both report types. |
| `reports/instructor/` | Output of **Instructor section reports**: one PDF per instructor and course. |
| `reports/course_section/` | Output of **Course section analysis**: one PDF per course section. |
| `generate_samples.py` | Rebuilds the CSV and all PDFs from a fixed random seed. |

## What the samples demonstrate

| Section | Instructor | Responses | Shows |
|---------|------------|-----------|-------|
| 0101-001 | Sample Instructor A | 18 | A typical full report |
| 0101-002 | Sample Instructor B | 12 | Same course, different instructor |
| 0102-001 | Sample Instructor A | 9 | One instructor teaching two courses |
| 0103-001 | Sample Instructor C | 14 | A third course |
| 0104-001 | Sample Instructor B | 3 | **Small-group suppression**: comments and demographics are withheld below 5 responses |

Two comments in the CSV contain a made-up email address and phone number
(`example.com`, `604-555-0142`). In the PDFs they appear as
`[redacted-email]` and `[redacted-phone]`, which shows the identifier scrubbing.

## Regenerate

From the repository root, with the app's dependencies installed:

```bash
python3 samples/generate_samples.py
```

The data uses a fixed seed, so the CSV is identical on every run. The course
section PDF names include the generation date.

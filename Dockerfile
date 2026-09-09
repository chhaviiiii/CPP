FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        libfreetype6 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py privacy_controls.py survey_analyzer.py comprehensive_course_section_analysis.py ./
COPY templates/ templates/
COPY static/ static/

ENV PORT=8080 \
    PYTHONUNBUFFERED=1

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')"

CMD gunicorn app:app --bind 0.0.0.0:8080 --workers 1 --timeout 300 --log-level warning --capture-output --access-logfile - --error-logfile -

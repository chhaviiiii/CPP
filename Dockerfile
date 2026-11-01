FROM python:3.15-slim@sha256:94d3426f1def7db4a106a232ac121bfd975393e5dfd40a619b955fae45fe7913

RUN apt-get update && apt-get install -y --no-install-recommends \
        libfreetype6 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 courseinsights \
    && useradd --uid 10001 --gid courseinsights --no-create-home --shell /usr/sbin/nologin courseinsights

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

COPY --chown=courseinsights:courseinsights app.py privacy_controls.py survey_analyzer.py comprehensive_course_section_analysis.py ./
COPY --chown=courseinsights:courseinsights templates/ templates/
COPY --chown=courseinsights:courseinsights static/ static/

ENV PORT=8080 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8080

USER courseinsights

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
    CMD python -c "import urllib.request; req=urllib.request.Request('http://127.0.0.1:8080/health', headers={'Host':'cpp.fly.dev'}); urllib.request.urlopen(req)"

CMD gunicorn app:app --bind 0.0.0.0:8080 --workers 1 --timeout 300 --log-level warning --capture-output --access-logfile - --error-logfile -

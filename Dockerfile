# The web app (webapp/). Used by docker-compose.yml and by the free hosting (Render).
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MEDIEDGE_DB=/data/mediedge.sqlite3 PORT=8000
WORKDIR /app
COPY webapp/backend/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd app && mkdir /data && chown app /data
COPY webapp webapp
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s CMD python -c "import os,urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health')"
# one process: SQLite is one file
CMD ["sh", "-c", "exec python -m uvicorn webapp.backend.app:app --host 0.0.0.0 --port $PORT"]

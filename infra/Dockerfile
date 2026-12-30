# Build from repo root: docker build -f infra/Dockerfile -t conveyancing-ai .
FROM python:3.12-slim
WORKDIR /srv
COPY services/api/requirements.txt services/api/requirements.txt
RUN pip install --no-cache-dir -r services/api/requirements.txt
COPY services/api services/api
COPY apps/web apps/web
COPY packages/shared packages/shared
WORKDIR /srv/services/api
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Build from repository root: docker build -f apps/worker/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
COPY apps/api/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api /app/apps/api
COPY apps/worker /app/apps/worker
RUN useradd --create-home xeno && chown -R xeno:xeno /app
USER xeno
CMD ["python", "apps/worker/worker/main.py"]

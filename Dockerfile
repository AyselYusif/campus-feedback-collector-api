FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 DATABASE_PATH=/data/feedback.db RATE_LIMIT_PER_MINUTE=30 MAX_BODY_BYTES=16384
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home appuser \
    && mkdir -p /data \
    && chown appuser:appuser /data
COPY src ./src
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c 'import os,urllib.request; urllib.request.urlopen("http://127.0.0.1:"+os.environ["PORT"]+"/v1/health", timeout=2).close()'
CMD ["sh","-c","exec python -m uvicorn src.app:create_from_env --factory --host 0.0.0.0 --port \"$PORT\" --workers 1 --no-access-log"]

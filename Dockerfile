FROM python:3.11-slim AS base

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api.py utils.py ./

RUN adduser --disabled-password --no-create-home appuser \
    && mkdir -p /app/data \
    && chown appuser:appuser /app/data
USER appuser

EXPOSE 5000

ENV USERS_DB_PATH=/app/data/users.db

VOLUME ["/app/data"]

CMD ["gunicorn", "api:app", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-"]

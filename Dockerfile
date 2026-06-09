FROM python:3.12-slim

# Buffersiz log va .pyc yozmaslik
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STATE_DIR=/app/data

WORKDIR /app

# Kutubxonalarni o'rnatish (kesh uchun alohida qatlam)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Skriptlarni nusxalash
COPY jira_telegram_notify.py healthcheck.py ./

# Xavfsizlik: root bo'lmagan foydalanuvchi ostida ishlatish
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser

# Konteyner sog'ligini kuzatish
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD ["python", "healthcheck.py"]

CMD ["python", "jira_telegram_notify.py"]

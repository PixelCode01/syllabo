FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SYLLABO_SKIP_SETUP=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd -m -u 1000 syllabo
COPY --chown=syllabo:syllabo . .
RUN mkdir -p /app/data /app/logs /app/exports && chown -R syllabo:syllabo /app/data /app/logs /app/exports
USER syllabo

CMD ["python", "main.py", "interactive"]

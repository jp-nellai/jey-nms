FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsnmp-dev snmp \
    && rm -rf /var/lib/apt/lists/*

COPY collector/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY collector/src/ ./src/
COPY config/ ./config/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

EXPOSE 8080 9464

CMD ["python", "-m", "src.main"]

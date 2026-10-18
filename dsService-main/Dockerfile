FROM python:3.11.4-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt setup.py ./
COPY src ./src

# Install production dependencies and download lightweight 12MB spaCy model
RUN pip install --no-cache-dir . \
    && python -m spacy download en_core_web_sm --no-deps

ENV FLASK_APP=src/app/main.py
ENV PYTHONUNBUFFERED=1

EXPOSE 8010

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD curl -f http://localhost:8010/health || exit 1

CMD ["python", "src/app/main.py"]
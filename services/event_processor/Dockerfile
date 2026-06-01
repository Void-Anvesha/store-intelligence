FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/event_processor/requirements.txt .
RUN apt-get update && apt-get install -y build-essential libpq-dev python3-dev gcc && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --upgrade pip setuptools wheel --disable-pip-version-check --default-timeout=1000 --retries=10
RUN pip install --disable-pip-version-check --no-cache-dir --default-timeout=1000 --retries=10 -r requirements.txt
COPY services/event_processor .
COPY shared ./shared
EXPOSE 9103
CMD ["python", "app/main.py"]

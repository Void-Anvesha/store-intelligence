FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/video_ingestion/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/video_ingestion .
COPY shared ./shared
EXPOSE 8081
CMD ["python", "app/main.py"]

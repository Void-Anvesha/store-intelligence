FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/detection/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/detection .
COPY shared ./shared
EXPOSE 9101
CMD ["python", "app/main.py"]

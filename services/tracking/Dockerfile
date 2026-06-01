FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/tracking/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/tracking .
COPY shared ./shared
EXPOSE 9102
CMD ["python", "app/main.py"]

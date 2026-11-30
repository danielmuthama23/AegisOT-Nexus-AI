FROM python:3.12-slim
WORKDIR /app
ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
CMD ["python","server.py"]

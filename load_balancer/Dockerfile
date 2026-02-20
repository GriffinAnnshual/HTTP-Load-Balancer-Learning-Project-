FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir requests

COPY load_balancer.py .

ENTRYPOINT ["python", "load_balancer.py"]

FROM python:3.12-slim

WORKDIR /app
COPY src/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY src /app

CMD ["python", "-m", "promogen.app"]

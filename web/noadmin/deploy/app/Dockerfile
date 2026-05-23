FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app.py /app/app.py
COPY templates /app/templates
COPY static /app/static

CMD ["gunicorn", "app:app", "-b", "0.0.0.0:5000", "-k", "gevent", "--workers", "1"]

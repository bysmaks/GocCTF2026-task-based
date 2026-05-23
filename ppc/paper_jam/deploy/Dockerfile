FROM python:3.12-slim

WORKDIR /app

COPY src /app/src
COPY deploy/app /app/app

RUN echo 'goctf{nash_lyubimi_bumazhniy_ib_%s}' > /flag.txt

EXPOSE 31337

CMD ["python3", "-u", "/app/app/server.py"]

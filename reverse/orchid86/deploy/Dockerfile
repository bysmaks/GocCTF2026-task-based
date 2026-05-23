FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3 \
    ca-certificates \
    libgl1 \
    libsdl2-2.0-0 \
    libsdl2-ttf-2.0-0 \
    libfontconfig1 \
    libexpat1 \
    libglib2.0-0 \
    libqt5core5t64 \
    libqt5gui5t64 \
    libqt5widgets5t64 \
    libxinerama1 \
    libxi6 \
    libxrandr2 \
    libxrender1 \
    libpulse0 \
    libasound2t64 \
    libflac12 \
    libsqlite3-0 \
    libutf8proc3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/deploy

COPY . /app/deploy

EXPOSE 31337

CMD ["python3", "/app/deploy/submit_server.py", "--host", "0.0.0.0", "--port", "31337"]

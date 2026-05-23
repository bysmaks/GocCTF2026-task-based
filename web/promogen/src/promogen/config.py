import os


SERVICE_NAME = "promogen"
HOST = os.getenv("PROMOGEN_HOST", "0.0.0.0")
PORT = int(os.getenv("PROMOGEN_PORT", "8000"))
RENDERER_URL = os.getenv("RENDERER_URL", "http://renderer:8002").rstrip("/")
JWT_SECRET = os.getenv("PROMOGEN_JWT_SECRET", "promogen-dev-secret")

BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "::1",
    "host.docker.internal",
    "brandhub",
    "renderer",
    "promogen",
}

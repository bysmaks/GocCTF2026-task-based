import os

SERVICE_NAME = "brandhub"
HOST = os.getenv("BRANDHUB_HOST", "0.0.0.0")
PORT = int(os.getenv("BRANDHUB_PORT", "8003"))
JWT_SECRET = os.getenv("BRANDHUB_JWT_SECRET", "brandhub-dev-secret")
PROMOGEN_URL = os.getenv("PROMOGEN_URL", "http://promogen:8001").rstrip("/")
RENDERER_URL = os.getenv("RENDERER_URL", "http://renderer:8002").rstrip("/")


def read_flag() -> str:
    try:
        with open("/flag.txt", "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return "FLAG is missing call the organizers right now"


FLAG = read_flag()

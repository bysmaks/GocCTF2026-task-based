import os


SERVICE_NAME = "renderer"
HOST = os.getenv("RENDERER_HOST", "0.0.0.0")
PORT = int(os.getenv("RENDERER_PORT", "8002"))
JWT_SECRET = os.getenv("RENDERER_JWT_SECRET", "renderer-dev-secret")
FETCH_TIMEOUT = float(os.getenv("FETCH_TIMEOUT", "3.0"))
PROMOGEN_URL = os.getenv("PROMOGEN_URL", "http://promogen:8001").rstrip("/")

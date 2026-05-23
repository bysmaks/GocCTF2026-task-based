from common.token_endpoint import register_token_validation_route

from .config import JWT_SECRET, SERVICE_NAME


def register_token_routes(app) -> None:
    register_token_validation_route(app, SERVICE_NAME, JWT_SECRET)

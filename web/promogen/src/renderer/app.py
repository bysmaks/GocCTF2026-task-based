from renderer import create_app
from renderer.config import HOST, PORT


app = create_app()


if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=False)

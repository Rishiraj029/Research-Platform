from fastapi.testclient import TestClient

from app.main import app


def test_homepage_returns_welcome_html() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<h1>⚡ FastAPI Backend</h1>" in response.text
    assert 'href="/docs"' in response.text
    assert 'href="/redoc"' in response.text

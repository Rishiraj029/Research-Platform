from fastapi.testclient import TestClient

from app.dependencies import get_connection
from app.main import app


class FakeConnection:
    def __init__(self, reachable: bool) -> None:
        self.reachable = reachable

    def is_reachable(self) -> bool:
        return self.reachable

    def close(self) -> None:
        pass


def test_health_reports_api_and_database_ok() -> None:
    app.dependency_overrides[get_connection] = lambda: FakeConnection(True)

    try:
        with TestClient(app) as client:
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok", "api": "ok", "neo4j": "ok"}
    finally:
        app.dependency_overrides.clear()


def test_health_reports_unreachable_database() -> None:
    app.dependency_overrides[get_connection] = lambda: FakeConnection(False)

    try:
        with TestClient(app) as client:
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {
            "status": "degraded",
            "api": "ok",
            "neo4j": "unreachable",
        }
    finally:
        app.dependency_overrides.clear()

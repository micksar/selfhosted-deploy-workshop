import pytest
from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as client:
        yield client


def test_health_returns_200(client):
    # Το /health πρέπει πάντα να απαντάει 200 όταν το process είναι ζωντανό
    response = client.get("/health")
    assert response.status_code == 200


def test_health_reports_healthy_status(client):
    # Το CI (staging) και το deploy job (master) βασίζονται και τα δύο σε
    # αυτό ακριβώς το json shape για να αποφασίσουν αν το app είναι OK
    data = client.get("/health").get_json()
    assert data["status"] == "healthy"
    assert "version" in data

from unittest.mock import patch

from fastapi.testclient import TestClient


def test_info_ok(client: TestClient) -> None:
    r = client.get("/info")
    assert r.status_code == 200
    data = r.json()
    assert "name" in data
    assert "model" in data


def test_health_ok(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code in (200, 503)
    data = r.json()
    assert "status" in data
    assert "database_ready" in data
    assert "model_ready" in data


def test_forward_unauthorized_401(client: TestClient, rgb_png: bytes, depth_png: bytes) -> None:
    r = client.post(
        "/forward",
        files={
            "file": ("rgb.png", rgb_png, "image/png"),
            "depth": ("depth.png", depth_png, "image/png"),
        },
    )
    assert r.status_code == 401


def test_forward_invalid_token_401(client: TestClient, rgb_png: bytes, depth_png: bytes) -> None:
    r = client.post(
        "/forward",
        files={
            "file": ("rgb.png", rgb_png, "image/png"),
            "depth": ("depth.png", depth_png, "image/png"),
        },
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert r.status_code == 401


def test_forward_validation_422(client: TestClient, auth_headers: dict[str, str]) -> None:
    r = client.post("/forward", headers=auth_headers)
    assert r.status_code == 422


def test_forward_ok(
    client: TestClient,
    auth_headers: dict[str, str],
    rgb_png: bytes,
    depth_png: bytes,
) -> None:
    with patch("app.api.v1.models.run_prediction") as mock_run:
        mock_run.return_value = {
            "model_version": "test",
            "prediction": 1,
            "boxes": [{"x0": 1, "y0": 1, "x1": 10, "y1": 10}],
            "latency_ms": 1.0,
        }
        r = client.post(
            "/forward",
            files={
                "file": ("rgb.png", rgb_png, "image/png"),
                "depth": ("depth.png", depth_png, "image/png"),
            },
            headers=auth_headers,
        )
    assert r.status_code == 200
    data = r.json()
    assert data["prediction"] == 1


def test_delete_history_unauthorized_401(client: TestClient) -> None:
    r = client.delete("/history")
    assert r.status_code == 401


def test_delete_history_authorized_204(client: TestClient, auth_headers: dict[str, str]) -> None:
    r = client.delete("/history", headers=auth_headers)
    assert r.status_code == 204


def test_stats_ok(client: TestClient) -> None:
    r = client.get("/stats")
    assert r.status_code == 200
    data = r.json()
    assert "total_calls" in data
    assert "routes" in data


def test_auth_register_and_login(client: TestClient) -> None:
    r = client.post("/auth/register", json={"username": "newuser", "password": "secret123"})
    assert r.status_code == 201
    r = client.post("/auth/login", json={"username": "newuser", "password": "secret123"})
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data

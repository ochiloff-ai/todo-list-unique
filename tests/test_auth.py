from tests.conftest import register_and_login


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_index_page_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Todo List" in r.text


def test_register_login_me(client):
    headers = register_and_login(client, "Bob@Example.com")
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "bob@example.com"


def test_duplicate_email_rejected(client):
    register_and_login(client)
    r = client.post("/api/auth/register", json={"email": "ALI@example.com", "password": "secret123"})
    assert r.status_code == 409


def test_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"email": "x@example.com", "password": "short"})
    assert r.status_code == 422


def test_wrong_password(client):
    register_and_login(client)
    r = client.post("/api/auth/login", data={"username": "ali@example.com", "password": "wrongpass"})
    assert r.status_code == 401


def test_protected_routes_need_token(client):
    assert client.get("/api/todos").status_code == 401
    assert client.get("/api/todos", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401

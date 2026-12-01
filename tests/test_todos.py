from datetime import date, timedelta

from tests.conftest import register_and_login


def create(client, auth, **fields):
    r = client.post("/api/todos", json={"title": "Task", **fields}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def test_crud_flow(client, auth):
    todo = create(client, auth, title="Write README", priority="high")
    assert todo["completed"] is False and todo["priority"] == "high"

    r = client.patch(f"/api/todos/{todo['id']}", json={"completed": True}, headers=auth)
    assert r.json()["completed"] is True
    assert r.json()["title"] == "Write README"  # untouched fields keep their values

    assert client.get(f"/api/todos/{todo['id']}", headers=auth).status_code == 200
    assert client.delete(f"/api/todos/{todo['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/todos/{todo['id']}", headers=auth).status_code == 404


def test_users_cannot_see_each_others_todos(client, auth):
    todo = create(client, auth, title="Private")
    other = register_and_login(client, "eve@example.com")
    assert client.get(f"/api/todos/{todo['id']}", headers=other).status_code == 404
    assert client.patch(f"/api/todos/{todo['id']}", json={"completed": True}, headers=other).status_code == 404
    assert client.delete(f"/api/todos/{todo['id']}", headers=other).status_code == 404
    assert client.get("/api/todos", headers=other).json()["total"] == 0


def test_filter_search_and_pagination(client, auth):
    create(client, auth, title="Buy milk", priority="low")
    create(client, auth, title="Fix login bug", priority="high", description="auth module")
    done = create(client, auth, title="Deploy app")
    client.patch(f"/api/todos/{done['id']}", json={"completed": True}, headers=auth)

    assert client.get("/api/todos?completed=true", headers=auth).json()["total"] == 1
    assert client.get("/api/todos?priority=high", headers=auth).json()["total"] == 1
    assert client.get("/api/todos?q=AUTH", headers=auth).json()["items"][0]["title"] == "Fix login bug"

    page = client.get("/api/todos?limit=2&offset=0", headers=auth).json()
    assert page["total"] == 3 and len(page["items"]) == 2


def test_sort_by_priority_is_ranked_not_alphabetical(client, auth):
    for p in ["medium", "high", "low"]:
        create(client, auth, title=p, priority=p)
    items = client.get("/api/todos?sort=priority&desc=true", headers=auth).json()["items"]
    assert [t["priority"] for t in items] == ["high", "medium", "low"]


def test_overdue_and_stats(client, auth):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    late = create(client, auth, title="Late", due_date=yesterday, priority="high")
    create(client, auth, title="Soon", due_date=tomorrow)
    finished = create(client, auth, title="Done late", due_date=yesterday)
    client.patch(f"/api/todos/{finished['id']}", json={"completed": True}, headers=auth)

    assert client.get(f"/api/todos/{late['id']}", headers=auth).json()["overdue"] is True
    overdue = client.get("/api/todos?overdue=true", headers=auth).json()
    assert [t["title"] for t in overdue["items"]] == ["Late"]

    s = client.get("/api/todos/stats", headers=auth).json()
    assert s == {
        "total": 3, "completed": 1, "pending": 2, "overdue": 1,
        "completion_rate": 33.3, "by_priority": {"low": 0, "medium": 2, "high": 1},
    }


def test_validation(client, auth):
    assert client.post("/api/todos", json={"title": ""}, headers=auth).status_code == 422
    assert client.post("/api/todos", json={"title": "x", "priority": "urgent"}, headers=auth).status_code == 422
    todo = create(client, auth)
    assert client.patch(f"/api/todos/{todo['id']}", json={"title": None}, headers=auth).status_code == 422

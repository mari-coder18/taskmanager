import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory DB per test
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def make(client, **kwargs):
    payload = {"title": "Task", **kwargs}
    r = client.post("/tasks", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_defaults(client):
    t = make(client, title="Write tests")
    assert t["status"] == "pending"
    assert t["priority"] == "medium"
    assert t["id"] == 1


def test_create_validation(client):
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    assert client.post("/tasks", json={}).status_code == 422


def test_get_and_404(client):
    t = make(client)
    assert client.get(f"/tasks/{t['id']}").json()["title"] == "Task"
    assert client.get("/tasks/999").status_code == 404


def test_update_partial(client):
    t = make(client, title="Old", description="keep me")
    r = client.put(f"/tasks/{t['id']}", json={"title": "New"})
    assert r.status_code == 200
    assert r.json()["title"] == "New"
    assert r.json()["description"] == "keep me"


def test_status_workflow(client):
    t = make(client)
    url = f"/tasks/{t['id']}"
    assert client.put(url, json={"status": "done"}).status_code == 409  # skip step
    assert client.put(url, json={"status": "in_progress"}).status_code == 200
    assert client.put(url, json={"status": "done"}).status_code == 200
    assert client.put(url, json={"status": "pending"}).status_code == 409  # no going back


def test_delete(client):
    t = make(client)
    assert client.delete(f"/tasks/{t['id']}").status_code == 204
    assert client.get(f"/tasks/{t['id']}").status_code == 404


def test_filter_and_sort(client):
    make(client, title="B", due_date="2026-12-20", priority="low")
    make(client, title="A", due_date="2026-12-10", priority="high")
    make(client, title="C")  # no due date
    t = make(client, title="D")
    client.put(f"/tasks/{t['id']}", json={"status": "in_progress"})

    r = client.get("/tasks", params={"status": "pending", "sort": "due_date"}).json()
    assert [i["title"] for i in r["items"]] == ["A", "B", "C"]  # no-due-date last
    assert r["total"] == 3

    r = client.get("/tasks", params={"sort": "-priority"}).json()
    assert r["items"][0]["title"] == "A"

    assert client.get("/tasks", params={"sort": "bogus"}).status_code == 422


def test_pagination(client):
    for i in range(5):
        make(client, title=f"T{i}")
    r = client.get("/tasks", params={"page": 2, "limit": 2}).json()
    assert len(r["items"]) == 2
    assert r["total"] == 5 and r["page"] == 2

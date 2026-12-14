import pytest
from app import create_app, db
from app.models import Watch, split_profit


def test_split_matches_your_example():
    assert split_profit(1700) == {"business": 850, "personal": 680, "reserve": 170}


def test_split_remainder_goes_to_reserve():
    s = split_profit(601)
    assert sum(s.values()) == 601


def test_loss_is_not_split():
    assert split_profit(-300) == {"business": -300, "personal": 0, "reserve": 0}


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                      "ADMIN_PASSWORD": "pw", "SECRET_KEY": "t"})
    with app.test_client() as c:
        yield c


def csrf(c):
    c.get("/login")
    with c.session_transaction() as s:
        return s["csrf"]


def test_requires_login(client):
    assert client.get("/").status_code == 302


def test_post_without_csrf_rejected(client):
    assert client.post("/login", data={"password": "pw"}).status_code == 400


def test_full_flow(client):
    t = csrf(client)
    client.post("/login", data={"password": "pw", "csrf": t})
    with client.session_transaction() as s:
        t = s["csrf"]
    r = client.post("/watch/new", data={"csrf": t, "name": "Seiko 5", "buy_price": "2000",
                    "buy_shipping": "300", "sell_price": "4000"})
    assert r.status_code == 302
    with client.application.app_context():
        w = db.session.get(Watch, 1)
        assert w.landed_cost == 2300 and w.profit == 1700
    assert b"1,700" in client.get("/").data


def test_health(client):
    assert client.get("/health").json == {"status": "ok"}

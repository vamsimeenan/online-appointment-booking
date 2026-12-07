import os
import tempfile
from datetime import date, timedelta

import pytest

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["DATABASE"] = path

import app as appmod  # noqa: E402


def next_weekday():
    d = date.today() + timedelta(days=1)
    while d.weekday() == 6:
        d += timedelta(days=1)
    return d.isoformat()


@pytest.fixture
def client():
    appmod.app.config["TESTING"] = True
    with appmod.app.app_context():
        appmod.get_db().execute("DELETE FROM appointments")
        appmod.get_db().commit()
    return appmod.app.test_client()


def payload(**over):
    data = dict(name="Vamsi", email="v@example.com", phone="9876543210",
                doctor="dr-rao", appt_date=next_weekday(), appt_time="10:00")
    data.update(over)
    return data


def test_booking_success(client):
    r = client.post("/", data=payload())
    assert r.status_code == 302 and "/confirmation/" in r.location


def test_double_booking_blocked(client):
    client.post("/", data=payload())
    r = client.post("/", data=payload(name="Other"))
    assert r.status_code == 409


def test_validation_errors(client):
    r = client.post("/", data=payload(phone="123", email="bad"))
    assert r.status_code == 400


def test_past_date_rejected(client):
    r = client.post("/", data=payload(appt_date="2020-01-01"))
    assert r.status_code == 400


def test_slots_exclude_booked(client):
    client.post("/", data=payload())
    slots = client.get(f"/api/slots?doctor=dr-rao&date={next_weekday()}").json
    assert "10:00" not in slots and "09:00" in slots


def test_admin_requires_login(client):
    assert client.get("/admin").status_code == 302


def test_admin_login_and_cancel(client):
    r = client.post("/", data=payload())
    appt_id = r.location.rsplit("/", 1)[-1]
    client.post("/admin/login", data={"password": "admin123"})
    assert b"Vamsi" in client.get("/admin").data
    client.post(f"/admin/cancel/{appt_id}")
    assert b"Vamsi" not in client.get("/admin").data

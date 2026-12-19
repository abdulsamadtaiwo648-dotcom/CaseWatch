"""The contact directory: data/contacts.json and GET /contacts. Every address is from a public source;
no phone number is invented, so a phone must be confirmed before it is added."""

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import CONTACTS_PATH, app

client = TestClient(app)
DATA = json.loads(Path(CONTACTS_PATH).read_text(encoding="utf-8"))
PHONE = re.compile(r"^\+?[0-9 ]{7,20}$")


def test_every_office_has_a_source_and_a_date_checked():
    for office in DATA["offices"]:
        assert office["source_url"].startswith("https://"), office["id"]
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", office["verified_on"]), office["id"]


def test_every_office_has_a_type_the_app_knows():
    assert {o["type"] for o in DATA["offices"]} <= {"court", "police", "correctional"}


def test_phone_numbers_are_empty_or_a_real_number_format():
    for office in DATA["offices"]:
        assert office["phone"] is None or PHONE.match(office["phone"]), office["id"]


def test_the_directory_says_phones_are_unconfirmed_until_called():
    assert "confirmed" in DATA["note"]


def test_ids_are_unique():
    ids = [o["id"] for o in DATA["offices"]]
    assert len(ids) == len(set(ids))


def test_contacts_route_returns_the_offices_without_a_key():
    response = client.get("/contacts")
    assert response.status_code == 200
    body = response.json()
    assert [o["id"] for o in body["offices"]] == [o["id"] for o in DATA["offices"]]
    assert body["note"] == DATA["note"]

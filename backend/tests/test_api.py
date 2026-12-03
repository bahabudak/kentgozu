from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.db.session import get_engine
from app.main import app


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_kentgozu.db"
    db_url = f"sqlite:///{db_file}"
    test_settings = Settings(
        database_url=db_url,
        upload_dir=str(tmp_path / "uploads"),
    )

    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_engine(db_url).dispose()


def test_health_and_reference_endpoints(client: TestClient):
    home_res = client.get("/")
    assert home_res.status_code == 200
    assert "KentGözü" in home_res.text

    css_res = client.get("/static/styles.css")
    assert css_res.status_code == 200

    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "ok", "database": "connected"}

    depts = client.get("/api/v1/departments")
    assert depts.status_code == 200
    assert len(depts.json()) >= 7

    cats = client.get("/api/v1/categories")
    assert cats.status_code == 200
    assert any(c["code"] == "OPEN_MANHOLE" for c in cats.json())

    teams = client.get("/api/v1/teams")
    assert teams.status_code == 200
    assert len(teams.json()) >= 4


def test_create_merge_list_and_update_issue(client: TestClient):
    # 1. Okul yakınına (38.4192, 27.1287) açık rögar bildirimi (+10 hassas nokta bonusu)
    res1 = client.post(
        "/api/v1/reports",
        data={
            "latitude": "38.4192",
            "longitude": "27.1287",
            "description": "Okul önünde rögar kapağı açık kalmış, tehlikeli.",
        },
        files={"photo": ("rogar.jpg", b"fake-jpeg-bytes", "image/jpeg")},
    )
    assert res1.status_code == 201, res1.text
    body1 = res1.json()
    assert body1["merged"] is False
    assert body1["classification"]["category_code"] == "OPEN_MANHOLE"
    assert body1["priority_breakdown"]["sensitive_place_bonus"] == 10
    assert body1["issue"]["priority_score"] == 100
    assert body1["issue"]["priority_level"] == "kritik"
    assert body1["issue"]["status"] == "open"
    photo_url = body1["report"]["photo_path"]
    assert photo_url.startswith("/uploads/") and photo_url.endswith(".jpg")

    # Yüklenen fotoğraf /uploads/... üzerinden erişilebilir olmalı
    photo_res = client.get(photo_url)
    assert photo_res.status_code == 200
    assert photo_res.content == b"fake-jpeg-bytes"

    issue_id = body1["issue"]["id"]
    tracking_code = body1["issue"]["tracking_code"]

    # 2. 50m içinden (~10m öteden) aynı tür ikinci bildirim -> mevcut olayla birleşmeli
    res2 = client.post(
        "/api/v1/reports",
        data={
            "latitude": "38.41928",
            "longitude": "27.12875",
            "description": "Aynı sokakta kapaksız rögar var.",
        },
    )
    assert res2.status_code == 201
    body2 = res2.json()
    assert body2["merged"] is True
    assert body2["issue"]["id"] == issue_id
    assert body2["issue"]["report_count"] == 2

    # 2b. Hassas nokta dışındaki bir çukur için mükerrer bildirimde öncelik puanı 45 -> 50 artmalı
    p1 = client.post(
        "/api/v1/reports",
        data={
            "latitude": "38.4557",
            "longitude": "27.1103",
            "description": "Sokak ortasında büyük asfalt çukuru var.",
        },
    ).json()
    assert p1["merged"] is False
    assert p1["issue"]["priority_score"] == 45

    p2 = client.post(
        "/api/v1/reports",
        data={
            "latitude": "38.45578",
            "longitude": "27.11035",
            "description": "Aynı çukur yüzünden araç hasar aldı.",
        },
    ).json()
    assert p2["merged"] is True
    assert p2["issue"]["id"] == p1["issue"]["id"]
    assert p2["issue"]["report_count"] == 2
    assert p2["priority_breakdown"]["duplicate_bonus"] == 5
    assert p2["issue"]["priority_score"] == 50

    # 3. Belirsiz açıklama -> manual_review kuyruğuna düşmeli
    res3 = client.post(
        "/api/v1/reports",
        data={
            "latitude": "38.4500",
            "longitude": "27.2000",
            "description": "Burada garip bir durum var.",
        },
    )
    assert res3.status_code == 201
    body3 = res3.json()
    assert body3["classification"]["category_code"] == "OTHER"
    assert body3["issue"]["status"] == "manual_review"
    assert body3["issue"]["priority_score"] == 25

    # 4. Listeleme önceliğe göre azalan sırada gelmeli
    list_res = client.get("/api/v1/issues")
    assert list_res.status_code == 200
    issues = list_res.json()
    assert len(issues) == 3
    assert issues[0]["priority_score"] >= issues[1]["priority_score"] >= issues[2]["priority_score"]

    # 5. Takip kodu ile detay sorgulama
    track_res = client.get(f"/api/v1/track/{tracking_code}")
    assert track_res.status_code == 200
    detail = track_res.json()
    assert len(detail["reports"]) == 2
    assert len(detail["history"]) == 2

    # 6. Ekip atama ve durum güncelleme
    team_id = client.get("/api/v1/teams").json()[0]["id"]
    patch_res = client.patch(
        f"/api/v1/issues/{issue_id}/status",
        json={"status": "resolved", "team_id": team_id, "note": "Kapak yenilendi."},
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["status"] == "resolved"
    assert updated["team_id"] == team_id
    assert updated["resolved_at"] is not None
    assert updated["history"][0]["new_status"] == "resolved"
    assert updated["history"][0]["note"] == "Kapak yenilendi."

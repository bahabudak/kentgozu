from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, Department, SensitivePlace, Team

SEED_DEPARTMENTS = [
    {"code": "FEN", "name": "Fen İşleri Müdürlüğü", "is_external": False},
    {"code": "IZSU", "name": "İZSU Genel Müdürlüğü", "is_external": True},
    {"code": "PARK", "name": "Park ve Bahçeler Müdürlüğü", "is_external": False},
    {"code": "TEMIZLIK", "name": "Temizlik İşleri Müdürlüğü", "is_external": False},
    {"code": "ZABITA", "name": "Zabıta Müdürlüğü", "is_external": False},
    {"code": "ULASIM", "name": "Ulaşım Hizmetleri", "is_external": False},
    {"code": "ELEKTRIK", "name": "Elektrik Dağıtım Şirketi", "is_external": True},
]

SEED_CATEGORIES = [
    ("OPEN_MANHOLE", "Açık / kırık rögar kapağı", "FEN", 90, 50),
    ("WATER_PIPE_BURST", "Su borusu patlağı", "IZSU", 85, 100),
    ("SEWAGE_OVERFLOW", "Kanalizasyon taşması", "IZSU", 80, 75),
    ("FALLEN_TREE", "Devrilmiş ağaç / kırık dal", "PARK", 70, 50),
    ("TRAFFIC_SIGN", "Hasarlı trafik levhası", "ULASIM", 50, 50),
    ("POTHOLE", "Yol çukuru / bozuk asfalt", "FEN", 45, 50),
    ("GARBAGE_OVERFLOW", "Taşan çöp konteyneri", "TEMIZLIK", 40, 50),
    ("SIDEWALK_DAMAGE", "Kırık kaldırım", "FEN", 35, 50),
    ("ILLEGAL_DUMPING", "Kaçak moloz / atık", "TEMIZLIK", 35, 50),
    ("STREETLIGHT", "Yanmayan sokak lambası", "ELEKTRIK", 30, 50),
    ("PARK_EQUIPMENT", "Kırık oyun parkı / bank", "PARK", 30, 50),
    ("OTHER", "Diğer", None, 20, 50),
]

SEED_TEAMS = [
    ("FEN", "Fen İşleri Saha Ekibi - 1"),
    ("IZSU", "İZSU Acil Müdahale Ekibi"),
    ("PARK", "Park ve Bahçeler Bakım Ekibi"),
    ("TEMIZLIK", "Temizlik Acil Toplama Ekibi"),
]

SEED_SENSITIVE_PLACES = [
    ("Konak Atatürk İlkokulu", "school", 38.4192, 27.1287),
    ("Alsancak Devlet Hastanesi", "hospital", 38.4361, 27.1428),
]


def seed_initial_data(db: Session) -> None:
    """Başlangıç birimleri, kategorileri, örnek ekipleri ve hassas noktaları idempotent yükler."""
    existing_depts = {
        dept.code: dept for dept in db.scalars(select(Department)).all()
    }
    for item in SEED_DEPARTMENTS:
        if item["code"] not in existing_depts:
            dept = Department(**item)
            db.add(dept)
            db.flush()
            existing_depts[dept.code] = dept

    existing_cats = set(db.scalars(select(Category.code)).all())
    for code, name, dept_code, base_urgency, radius_m in SEED_CATEGORIES:
        if code not in existing_cats:
            dept = existing_depts.get(dept_code) if dept_code else None
            db.add(
                Category(
                    code=code,
                    name=name,
                    department_id=dept.id if dept else None,
                    base_urgency=base_urgency,
                    dedup_radius_m=radius_m,
                )
            )

    existing_teams = set(db.scalars(select(Team.name)).all())
    for dept_code, team_name in SEED_TEAMS:
        dept = existing_depts.get(dept_code)
        if dept and team_name not in existing_teams:
            db.add(Team(department_id=dept.id, name=team_name))

    existing_places = set(db.scalars(select(SensitivePlace.name)).all())
    for name, kind, lat, lon in SEED_SENSITIVE_PLACES:
        if name not in existing_places:
            db.add(SensitivePlace(name=name, kind=kind, latitude=lat, longitude=lon))

    db.commit()

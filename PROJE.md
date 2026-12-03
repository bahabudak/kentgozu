# KentGözü

**Çek-Gönder & Önceliklendir: Belediye altyapı ve çevre sorunları için yapay zeka destekli bildirim, sınıflandırma ve önceliklendirme sistemi**

> Bu dosya projenin ana tanım belgesidir (proje MD dosyası). Hem hocaya teslim edilir hem de Claude Code'a verilerek proje bu dosyaya göre sıfırdan oluşturulur. Claude Code'a başlarken: *"PROJE.md dosyasını oku ve 15. bölümdeki adımlara göre projeyi oluştur."*

| | |
|---|---|
| **Proje adı** | KentGözü (kısa ad: `kentgozu`) |
| **Konu alanı** | Kamu sorunları – belediyeler ve muhtarlıklar |
| **Ekip** | 4 kişi (1 proje lideri + 3 geliştirici) |
| **Proje yönetimi** | Jira (Scrum, 2 haftalık sprintler) |
| **Versiyonlama** | Git + GitHub |
| **Backend** | Python 3.12 + FastAPI |
| **Frontend** | React + TypeScript (Vite) – mobil uyumlu PWA |
| **Veritabanı** | PostgreSQL 16 + PostGIS 3.4 |
| **Yapay zeka** | Claude API (görüntü + metin sınıflandırma) |

---

## İçindekiler

1. [Proje amacı ve çözdüğü sorun](#1-proje-amacı-ve-çözdüğü-sorun)
2. [Hedef kitle](#2-hedef-kitle)
3. [Kullanılan teknolojiler](#3-kullanılan-teknolojiler)
4. [Sistem nasıl çalışır](#4-sistem-nasıl-çalışır)
5. [Mimari](#5-mimari)
6. [Veritabanı tasarımı](#6-veritabanı-tasarımı)
7. [Yapay zeka ile sınıflandırma](#7-yapay-zeka-ile-sınıflandırma)
8. [Mükerrer bildirim birleştirme ve önceliklendirme](#8-mükerrer-bildirim-birleştirme-ve-önceliklendirme)
9. [API uç noktaları](#9-api-uç-noktaları)
10. [Ekranlar ve kullanıcı rolleri](#10-ekranlar-ve-kullanıcı-rolleri)
11. [Ekip ve görev dağılımı](#11-ekip-ve-görev-dağılımı)
12. [Jira planı: epikler ve sprintler](#12-jira-planı-epikler-ve-sprintler)
13. [Git ve GitHub çalışma düzeni](#13-git-ve-github-çalışma-düzeni)
14. [Zamanlama, maliyet ve kazanç modeli](#14-zamanlama-maliyet-ve-kazanç-modeli)
15. [Claude Code ile geliştirme adımları](#15-claude-code-ile-geliştirme-adımları)
16. [Kullanılan MCP'ler ve skill'ler](#16-kullanılan-mcpler-ve-skiller)
17. [Güvenlik ve KVKK](#17-güvenlik-ve-kvkk)
18. [Sunum ve olası hoca soruları](#18-sunum-ve-olası-hoca-soruları)

---

## 1. Proje amacı ve çözdüğü sorun

### Sorun

Belediyelere her gün çağrı merkezi, web formu, sosyal medya ve muhtarlıklar üzerinden yüzlerce şikayet gelir: bozuk yol, patlayan su borusu, taşan çöp konteyneri, açık rögar kapağı, devrilmiş ağaç...

Bugünkü süreçte:

- **Her şikayet bir personel tarafından elle okunur ve sınıflandırılır.** Bu yavaştır ve pahalıdır.
- **Şikayetler yanlış birime gider.** Örneğin su kaçağı Fen İşleri'ne gider, oradan İZSU'ya aktarılır ve günler kaybedilir.
- **Acil durumlar kaybolur.** Açık bir rögar kapağı, "parktaki bank kırık" şikayetiyle aynı kuyrukta bekler.
- **Aynı sorun onlarca kez bildirilir.** Bir caddedeki çukur için 40 ayrı kayıt açılır, 40 ayrı personel zamanı harcanır.
- **Vatandaş geri bildirim alamaz.** Şikayetinin ne durumda olduğunu bilmez ve tekrar arar.

### Amaç

Vatandaşın **fotoğraf çekip konumuyla birlikte tek tuşla gönderdiği**, sistemin ise:

1. Fotoğrafı ve açıklamayı **yapay zeka ile analiz edip** sorunun türünü ve sorumlu birimi otomatik belirlediği,
2. **0–100 arası bir aciliyet skoru** verdiği,
3. Aynı bölgedeki aynı sorunu bildiren kayıtları **PostGIS ile tek bir olayda birleştirdiği**,
4. Olayları **öncelik sırasına göre** ilgili birimin ve saha ekibinin ekranına düşürdüğü,
5. Vatandaşa çözüm sürecini **anlık olarak gösterdiği**

bir platform geliştirmek.

### Ölçülebilir hedefler

| Hedef | Ölçüt |
|---|---|
| Doğru birime yönlendirme | Test setinde en az %85 doğru kategori |
| Sınıflandırma süresi | Bildirim başına 10 saniyeden kısa |
| Mükerrer kayıt azaltma | Aynı sorun için açılan kayıtları tek olayda toplama |
| Acil durum tespiti | "Kritik" etiketli olaylar 1 dakika içinde operatör ekranının en üstünde |

---

## 2. Hedef kitle

| Kullanıcı | Sistemden ne alır |
|---|---|
| **Vatandaşlar** | Fotoğraf + konumla 30 saniyede bildirim, durum takibi, çözüldüğünde bildirim |
| **İlçe belediyeleri** | Otomatik sınıflandırılmış ve önceliklendirilmiş iş kuyruğu, birim bazlı raporlar |
| **Büyükşehir belediyeleri** | İlçeler ve bağlı kuruluşlar (ör. İZSU) arasında doğru yönlendirme, şehir geneli harita |
| **Mahalle muhtarlıkları** | Kendi mahallesindeki sorunları görme, vatandaş adına bildirim girme |
| **Saha ekipleri** | Mobil ekranda öncelik sırasına göre iş listesi, haritada konum, "çözüldü" fotoğrafı yükleme |

Pilot bölge olarak **İzmir** (bir ilçe belediyesi + İZSU yönlendirmesi) senaryosu kullanılır.

---

## 3. Kullanılan teknolojiler

| Katman | Teknoloji | Neden |
|---|---|---|
| Backend | **Python 3.12, FastAPI** | Hocanın şartı; hızlı, async, otomatik Swagger dokümantasyonu |
| ORM / migrasyon | SQLAlchemy 2.0, GeoAlchemy2, Alembic | PostGIS tiplerini Python'da kullanmak, şema sürümleme |
| Doğrulama | Pydantic v2 | İstek/yanıt şemaları, AI çıktısının doğrulanması |
| Veritabanı | **PostgreSQL 16 + PostGIS 3.4** | Konumsal sorgular (mesafe, poligon içinde mi) |
| Yapay zeka | **Claude API** (`anthropic` Python SDK), model `claude-opus-5-5` | Fotoğraf + metni birlikte anlama, yapılandırılmış JSON çıktı |
| Görüntü işleme | Pillow, OpenCV | EXIF'ten GPS okuma, boyut küçültme, yüz/plaka bulanıklaştırma (KVKK) |
| Dosya depolama | Yerel disk (geliştirme), MinIO / S3 uyumlu depolama (canlı) | Fotoğrafları veritabanı dışında tutmak |
| Kimlik doğrulama | JWT (OAuth2 password flow), bcrypt | Rol tabanlı yetki |
| Frontend | **React 18 + TypeScript + Vite** | Bileşen yapısı, geniş kütüphane desteği |
| Harita | Leaflet + OpenStreetMap | Ücretsiz, API anahtarı gerektirmez |
| UI | Tailwind CSS, TanStack Query | Hızlı arayüz, sunucu verisi önbellekleme |
| Mobil | PWA (Progressive Web App) | Telefondan kamera ve GPS erişimi, uygulama mağazası gerekmez |
| Test | pytest, httpx, Vitest | Backend ve frontend testleri |
| Ortam | Docker, Docker Compose | Herkesin aynı ortamda çalışması |
| CI | GitHub Actions | Her PR'da test ve lint |
| Proje yönetimi | **Jira** (Scrum board) | Hocanın şartı |
| Versiyonlama | **Git + GitHub** | Hocanın şartı |
| Geliştirme aracı | **Claude Code** | Bu MD dosyasından projeyi oluşturmak |

> **Frontend notu:** Ödevde frontend serbest bırakılmış, .NET de örnek olarak verilmiştir. Harita ve kamera desteği hazır, mobil tarayıcıda PWA olarak çalışabildiği için **React** seçilmiştir. Backend bir REST API olduğundan istenirse aynı API'ye ASP.NET Core Blazor ile ikinci bir arayüz yazılabilir.

---

## 4. Sistem nasıl çalışır

```mermaid
sequenceDiagram
    actor V as Vatandaş
    participant F as Frontend (PWA)
    participant A as FastAPI
    participant AI as Claude API
    participant DB as PostgreSQL + PostGIS
    actor O as Operatör / Saha ekibi

    V->>F: Fotoğraf çeker, konum otomatik alınır, kısa açıklama yazar
    F->>A: POST /api/v1/reports (foto + enlem/boylam + açıklama)
    A->>A: EXIF temizle, yüz/plaka bulanıklaştır, boyut küçült
    A->>AI: Fotoğraf + açıklama → kategori, birim, aciliyet (JSON)
    AI-->>A: {kategori, birim, aciliyet_skoru, özet, güven}
    A->>DB: 50 m içinde aynı kategoride açık olay var mı? (ST_DWithin)
    alt Mükerrer olay var
        A->>DB: Bildirimi mevcut olaya bağla, bildirim sayısını artır, önceliği yeniden hesapla
    else Yeni olay
        A->>DB: Yeni olay oluştur, birime ata
    end
    A-->>F: Takip numarası + tahmini birim
    DB-->>O: Öncelik sıralı iş kuyruğu (kritikler en üstte)
    O->>A: Durum güncelle (atandı → sahada → çözüldü + foto)
    A-->>V: "Bildiriminiz çözüldü" bildirimi
```

**Adım adım:**

1. **Bildirim:** Vatandaş PWA'dan fotoğraf çeker. Konum tarayıcının GPS'inden, yoksa fotoğrafın EXIF verisinden alınır. Kullanıcı haritada pini düzeltebilir.
2. **Ön işleme:** Fotoğraf 1568 px'e küçültülür. EXIF meta verisi silinir. Yüzler ve plakalar bulanıklaştırılır.
3. **AI sınıflandırma:** Claude fotoğrafı ve açıklamayı okur. Kategoriyi, sorumlu birimi, 0–100 aciliyet skorunu ve tek cümlelik özeti JSON olarak döner. Güven 0.6'nın altındaysa kayıt "manuel inceleme" kuyruğuna düşer.
4. **Birleştirme:** PostGIS ile 50 metre içinde, aynı kategoride, kapanmamış bir olay aranır. Bulunursa bildirim o olaya eklenir.
5. **Önceliklendirme:** Öncelik skoru AI aciliyeti, bildirim sayısı, okul/hastane yakınlığı ve bekleme süresinden hesaplanır (bkz. Bölüm 8).
6. **İş akışı:** Operatör olayı saha ekibine atar. Saha ekibi "çözüldü" fotoğrafı yükler. Vatandaşa bildirim gider.

---

## 5. Mimari

```mermaid
flowchart LR
    subgraph İstemci
        P[Vatandaş PWA]
        OP[Operatör Paneli]
        SE[Saha Ekibi Mobil]
        MU[Muhtar Paneli]
    end
    subgraph Sunucu [Docker Compose]
        API[FastAPI<br/>REST API]
        W[Arka plan görevi<br/>AI sınıflandırma]
        S[(Fotoğraf depolama<br/>MinIO / disk)]
        DB[(PostgreSQL + PostGIS)]
    end
    C[Claude API]

    P & OP & SE & MU -->|HTTPS + JWT| API
    API --> DB
    API --> S
    API --> W
    W --> C
    W --> DB
```

- AI çağrısı birkaç saniye sürebileceği için bildirim önce `classifying` durumuyla kaydedilir. Sınıflandırma FastAPI `BackgroundTasks` ile arka planda yapılır. Frontend durumu tekrar sorgulayarak günceller.
- Claude API'ye erişilemezse kayıt `manual_review` kuyruğuna düşer. Sistem durmaz.

### Klasör yapısı

```
kentgozu/
├── PROJE.md                  # bu dosya
├── CLAUDE.md                 # Claude Code için kısa çalışma kuralları
├── docker-compose.yml
├── .github/workflows/ci.yml
├── backend/
│   ├── pyproject.toml
│   ├── alembic/              # migrasyonlar
│   ├── app/
│   │   ├── main.py
│   │   ├── core/             # config, security (JWT), db session
│   │   ├── models/           # SQLAlchemy modelleri
│   │   ├── schemas/          # Pydantic şemaları
│   │   ├── api/v1/           # router'lar: auth, reports, issues, departments, stats
│   │   ├── services/
│   │   │   ├── ai_classifier.py   # Claude entegrasyonu
│   │   │   ├── image_utils.py     # EXIF, resize, blur
│   │   │   ├── dedup.py           # PostGIS mükerrer kontrolü
│   │   │   └── priority.py        # öncelik formülü
│   │   └── seed/             # birimler, kategoriler, örnek veriler
│   └── tests/
└── frontend/
    ├── package.json
    └── src/
        ├── pages/            # Report, Track, OperatorDashboard, FieldTasks, Admin
        ├── components/       # MapView, PhotoCapture, IssueCard, PriorityBadge
        ├── api/              # API istemcisi
        └── hooks/
```

---

## 6. Veritabanı tasarımı

PostgreSQL + PostGIS kullanılır. Konumlar `geography(Point, 4326)` tipinde tutulur. Bu sayede mesafeler doğrudan **metre** cinsinden hesaplanır.

**Temel kavram:** Vatandaşın her gönderimi bir **bildirim** (`reports`) kaydıdır. Aynı sorunu anlatan bildirimler tek bir **olay** (`issues`) altında toplanır. Belediye bildirimlerle değil, olaylarla çalışır.

```mermaid
erDiagram
    DEPARTMENTS ||--o{ CATEGORIES : "sorumlu"
    DEPARTMENTS ||--o{ TEAMS : "sahip"
    DEPARTMENTS ||--o{ USERS : "çalışan"
    CATEGORIES ||--o{ ISSUES : "türü"
    ISSUES ||--o{ REPORTS : "birleştirir"
    ISSUES ||--o{ ISSUE_HISTORY : "durum geçmişi"
    TEAMS ||--o{ ISSUES : "atanır"
    USERS ||--o{ REPORTS : "gönderir"
    NEIGHBORHOODS ||--o{ ISSUES : "içinde"
```

### Tablolar

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TYPE user_role    AS ENUM ('citizen', 'operator', 'field', 'muhtar', 'admin');
CREATE TYPE issue_status AS ENUM ('classifying', 'manual_review', 'open', 'assigned',
                                  'in_progress', 'resolved', 'rejected');

-- Belediye birimleri: Fen İşleri, Park ve Bahçeler, Temizlik İşleri, İZSU, Zabıta...
CREATE TABLE departments (
    id          SERIAL PRIMARY KEY,
    code        VARCHAR(30) UNIQUE NOT NULL,      -- 'FEN', 'PARK', 'TEMIZLIK', 'IZSU'
    name        VARCHAR(120) NOT NULL,
    is_external BOOLEAN DEFAULT FALSE              -- İZSU, elektrik dağıtım gibi dış kurum
);

-- Sorun kategorileri ve varsayılan birimi
CREATE TABLE categories (
    id             SERIAL PRIMARY KEY,
    code           VARCHAR(40) UNIQUE NOT NULL,    -- 'POTHOLE', 'OPEN_MANHOLE', 'WATER_LEAK'...
    name           VARCHAR(120) NOT NULL,
    department_id  INT REFERENCES departments(id),
    base_urgency   SMALLINT DEFAULT 30,            -- kategorinin taban aciliyeti
    dedup_radius_m INT DEFAULT 50                  -- birleştirme yarıçapı
);

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(200) UNIQUE NOT NULL,
    full_name     VARCHAR(120),
    phone         VARCHAR(20),
    password_hash VARCHAR(200) NOT NULL,
    role          user_role NOT NULL DEFAULT 'citizen',
    department_id INT REFERENCES departments(id),  -- operatör/saha için
    neighborhood_id INT,                            -- muhtar için
    created_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE teams (
    id            SERIAL PRIMARY KEY,
    department_id INT REFERENCES departments(id),
    name          VARCHAR(120) NOT NULL
);

-- Mahalle sınırları (muhtar paneli ve raporlar için)
CREATE TABLE neighborhoods (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(120) NOT NULL,
    district VARCHAR(120) NOT NULL,
    boundary geography(MultiPolygon, 4326)
);

-- Okul, hastane, kreş gibi hassas noktalar (öncelik bonusu için)
CREATE TABLE sensitive_places (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(200),
    kind     VARCHAR(30),                          -- 'school', 'hospital', 'kindergarten'
    location geography(Point, 4326) NOT NULL
);

-- OLAY: birleştirilmiş tekil sorun
CREATE TABLE issues (
    id               SERIAL PRIMARY KEY,
    tracking_code    VARCHAR(12) UNIQUE NOT NULL,  -- vatandaşa verilen kod, ör. 'KG-7F3K2A'
    category_id      INT REFERENCES categories(id),
    department_id    INT REFERENCES departments(id),
    neighborhood_id  INT REFERENCES neighborhoods(id),
    team_id          INT REFERENCES teams(id),
    location         geography(Point, 4326) NOT NULL,
    address_text     VARCHAR(300),
    title            VARCHAR(200),
    ai_summary       TEXT,
    ai_urgency       SMALLINT CHECK (ai_urgency BETWEEN 0 AND 100),
    priority_score   SMALLINT CHECK (priority_score BETWEEN 0 AND 100),
    report_count     INT DEFAULT 1,
    status           issue_status DEFAULT 'classifying',
    resolved_photo   VARCHAR(300),
    created_at       TIMESTAMPTZ DEFAULT now(),
    updated_at       TIMESTAMPTZ DEFAULT now(),
    resolved_at      TIMESTAMPTZ
);
CREATE INDEX idx_issues_location ON issues USING GIST (location);
CREATE INDEX idx_issues_queue    ON issues (department_id, status, priority_score DESC);

-- BİLDİRİM: vatandaşın tek bir gönderimi
CREATE TABLE reports (
    id            SERIAL PRIMARY KEY,
    issue_id      INT REFERENCES issues(id),
    user_id       INT REFERENCES users(id),
    photo_path    VARCHAR(300) NOT NULL,
    description   TEXT,
    location      geography(Point, 4326) NOT NULL,
    ai_raw        JSONB,                           -- AI'nin ham çıktısı (denetim için)
    ai_confidence REAL,
    created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_reports_location ON reports USING GIST (location);

-- Durum geçmişi (kim, ne zaman, neyi değiştirdi)
CREATE TABLE issue_history (
    id         SERIAL PRIMARY KEY,
    issue_id   INT REFERENCES issues(id),
    user_id    INT REFERENCES users(id),
    old_status issue_status,
    new_status issue_status,
    note       TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
```

### Başlangıç verisi (seed)

| Kategori kodu | Kategori | Birim | Taban aciliyet |
|---|---|---|---|
| `OPEN_MANHOLE` | Açık / kırık rögar kapağı | Fen İşleri (yağmur suyu ise İZSU) | 90 |
| `WATER_PIPE_BURST` | Su borusu patlağı | İZSU | 85 |
| `SEWAGE_OVERFLOW` | Kanalizasyon taşması | İZSU | 80 |
| `FALLEN_TREE` | Devrilmiş ağaç / kırık dal | Park ve Bahçeler | 70 |
| `POTHOLE` | Yol çukuru / bozuk asfalt | Fen İşleri | 45 |
| `SIDEWALK_DAMAGE` | Kırık kaldırım | Fen İşleri | 35 |
| `GARBAGE_OVERFLOW` | Taşan çöp konteyneri | Temizlik İşleri | 40 |
| `ILLEGAL_DUMPING` | Kaçak moloz / atık | Temizlik İşleri + Zabıta | 35 |
| `STREETLIGHT` | Yanmayan sokak lambası | Elektrik dağıtım şirketine yönlendirme | 30 |
| `PARK_EQUIPMENT` | Kırık oyun parkı / bank | Park ve Bahçeler | 30 |
| `TRAFFIC_SIGN` | Hasarlı trafik levhası | Ulaşım / Fen İşleri | 50 |
| `OTHER` | Diğer | Manuel inceleme | 20 |

---

## 7. Yapay zeka ile sınıflandırma

### Neden Claude?

- Fotoğrafı ve vatandaşın Türkçe açıklamasını **aynı anda** yorumlayabilir.
- Ayrı bir görüntü modeli eğitmeye gerek kalmaz. Bunun için binlerce etiketli fotoğraf gerekirdi.
- **Yapılandırılmış çıktı** (JSON şeması) desteği vardır. Dönen cevap her zaman Pydantic modeline uyar.

### Model ve ayarlar

| Ayar | Değer | Açıklama |
|---|---|---|
| Model | `claude-opus-5-5` | Varsayılan model. Maliyet düşürülmek istenirse `claude-haiku-5-5` ile test edilip karşılaştırılabilir. |
| Effort | `low` | Sınıflandırma basit bir iş. Düşük effort daha hızlı ve ucuz. |
| Çıktı | Pydantic modeli ile yapılandırılmış çıktı (`messages.parse`) | Geçersiz JSON riski yok |
| Hata durumu | `stop_reason == "refusal"` veya API hatası → `manual_review` | Sistem durmaz |
| Fallback | Sunucu tarafı fallback (`fallbacks: "default"`) açık | Reddedilen istek başka modelle yeniden denenir |

### Çıktı şeması

```python
from typing import Literal
from pydantic import BaseModel, Field

class Classification(BaseModel):
    is_valid_report: bool = Field(description="Fotoğraf gerçekten bir kamu altyapı/çevre sorunu mu? Selfie, reklam, alakasız görsel ise false")
    category_code: Literal["OPEN_MANHOLE", "WATER_PIPE_BURST", "SEWAGE_OVERFLOW", "FALLEN_TREE",
                           "POTHOLE", "SIDEWALK_DAMAGE", "GARBAGE_OVERFLOW", "ILLEGAL_DUMPING",
                           "STREETLIGHT", "PARK_EQUIPMENT", "TRAFFIC_SIGN", "OTHER"]
    urgency_score: int = Field(ge=0, le=100, description="Can ve mal güvenliğine göre aciliyet")
    urgency_level: Literal["kritik", "yuksek", "orta", "dusuk"]
    hazards: list[str] = Field(description="Görülen tehlikeler, ör. 'yaya düşebilir', 'trafiği kapatıyor'")
    title: str = Field(description="En fazla 80 karakterlik Türkçe başlık")
    summary: str = Field(description="Operatör için tek cümlelik Türkçe özet")
    confidence: float = Field(ge=0, le=1)
```

### Örnek kullanım (`services/ai_classifier.py`)

```python
import base64
import anthropic

client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortam değişkeninden okunur

SYSTEM_PROMPT = """Sen bir belediyenin şikayet sınıflandırma asistanısın.
Vatandaşın gönderdiği fotoğrafı ve açıklamayı incele; sorunun kategorisini ve aciliyetini belirle.
Aciliyet ölçütü: can güvenliği riski (açık rögar, sarkan kablo, yolu kapatan ağaç) 80-100;
hizmet kesintisi veya yayılan hasar (su patlağı, kanalizasyon) 60-85; günlük yaşamı etkileyen
sorunlar (çukur, taşan çöp) 30-60; estetik/küçük sorunlar 0-30.
Fotoğraf bir kamu sorunu göstermiyorsa is_valid_report=false döndür."""

def classify(image_bytes: bytes, media_type: str, description: str | None) -> Classification:
    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low"},
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": image_b64}},
                {"type": "text", "text": f"Vatandaş açıklaması: {description or '(yok)'}"},
            ],
        }],
        output_format=Classification,
    )
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise ClassificationFailed()  # çağıran taraf kaydı manual_review'a alır
    return response.parsed_output
```

> Claude Code bu dosyayı yazarken `claude-api` skill'ini kullanmalı. Böylece SDK çağrıları (sunucu tarafı fallback dahil) güncel dokümantasyona göre yazılır.

### Kurallar

- `is_valid_report = false` → kayıt `rejected` olur, operatöre bilgi düşer (spam filtresi).
- `confidence < 0.6` veya kategori `OTHER` → `manual_review` kuyruğu.
- AI'nin ham çıktısı `reports.ai_raw` sütununda saklanır. Operatör AI'nin kararını değiştirebilir. Bu düzeltmeler ileride doğruluk ölçümü için kullanılır.
- **Doğruluk testi:** Ekip 100 adet etiketli örnek fotoğraf toplar (açık kaynak görseller + kendi çekimleri). `tests/eval_classifier.py` betiği doğruluk oranını raporlar. Hedef %85.

---

## 8. Mükerrer bildirim birleştirme ve önceliklendirme

### Birleştirme kuralı

Yeni bir bildirim, şu şartların **hepsi** sağlanırsa mevcut bir olaya bağlanır:

- Aynı kategori,
- Olay kapanmamış (`resolved` veya `rejected` değil),
- Mesafe kategorinin `dedup_radius_m` değerinden az (varsayılan 50 m),
- Olay son 14 gün içinde açılmış.

```sql
-- :lon, :lat, :category_id parametre
SELECT i.id,
       ST_Distance(i.location, ST_MakePoint(:lon, :lat)::geography) AS mesafe_m
FROM issues i
JOIN categories c ON c.id = i.category_id
WHERE i.category_id = :category_id
  AND i.status NOT IN ('resolved', 'rejected')
  AND i.created_at > now() - interval '14 days'
  AND ST_DWithin(i.location, ST_MakePoint(:lon, :lat)::geography, c.dedup_radius_m)
ORDER BY mesafe_m
LIMIT 1;
```

`ST_DWithin` GIST indeksini kullandığı için binlerce kayıtta da milisaniyeler içinde çalışır.

### Öncelik formülü

```
öncelik = min(100,
      AI aciliyet skoru                         (0–100)
    + 5 × (bildirim_sayısı − 1)                 (en fazla +20)
    + 10  eğer 200 m içinde okul/hastane/kreş varsa
    + 2 × açık kalınan gün sayısı               (en fazla +10)
)
```

| Seviye | Öncelik | Hedef müdahale süresi | Ekranda |
|---|---|---|---|
| Kritik | 80–100 | 4 saat | Kırmızı, sesli uyarı, listenin en üstü |
| Yüksek | 60–79 | 24 saat | Turuncu |
| Orta | 30–59 | 3 gün | Sarı |
| Düşük | 0–29 | 7 gün | Gri |

Öncelik; yeni bildirim eklendiğinde, durum değiştiğinde ve her gece çalışan bir görevle (bekleme süresi bonusu için) yeniden hesaplanır.

---

## 9. API uç noktaları

Tüm uç noktalar `/api/v1` altındadır. Swagger dokümantasyonu `/docs` adresinden otomatik oluşur.

| Metot | Yol | Rol | Açıklama |
|---|---|---|---|
| POST | `/auth/register` | herkes | Vatandaş kaydı |
| POST | `/auth/login` | herkes | JWT token alır |
| GET | `/auth/me` | giriş yapmış | Profil |
| POST | `/reports` | citizen, muhtar | Fotoğraf + konum + açıklama ile bildirim (multipart) |
| GET | `/reports/mine` | citizen | Kendi bildirimlerim ve durumları |
| GET | `/track/{tracking_code}` | herkes | Takip kodu ile durum sorgulama |
| GET | `/issues` | operator, admin | Filtre: birim, durum, kategori, öncelik, bbox; öncelik sıralı |
| GET | `/issues/map` | operator, muhtar, admin | Harita için GeoJSON |
| GET | `/issues/{id}` | operator, field, admin | Detay, bağlı bildirimler, geçmiş |
| PATCH | `/issues/{id}` | operator | Kategori/birim düzeltme, ekip atama |
| POST | `/issues/{id}/status` | operator, field | Durum değiştirme (+ not, çözüm fotoğrafı) |
| POST | `/issues/{id}/merge` | operator | İki olayı elle birleştirme |
| GET | `/field/tasks` | field | Ekibe atanmış işler, öncelik ve mesafeye göre sıralı |
| GET | `/neighborhoods/{id}/issues` | muhtar | Mahalledeki olaylar |
| GET | `/stats/summary` | admin | Birim bazlı açık iş, ortalama çözüm süresi, kategori dağılımı |
| GET/POST | `/departments`, `/categories`, `/teams` | admin | Tanım yönetimi |

---

## 10. Ekranlar ve kullanıcı rolleri

| Ekran | Kullanıcı | İçerik |
|---|---|---|
| **Bildir** | Vatandaş | Kamera butonu, otomatik konum + haritada pin düzeltme, açıklama, gönder → takip kodu |
| **Bildirimlerim / Takip** | Vatandaş | Durum çizelgesi (alındı → birime iletildi → sahada → çözüldü), çözüm fotoğrafı |
| **Operatör paneli** | Belediye çalışanı | Solda öncelik sıralı kuyruk, sağda harita; kritikler kırmızı; AI önerisini onayla/düzelt; ekibe ata |
| **Manuel inceleme** | Operatör | AI'nin emin olamadığı kayıtlar |
| **Saha görevleri** | Saha ekibi (mobil) | Bugünkü işler, "yol tarifi" (harita linki), "çözüldü" + fotoğraf |
| **Muhtar paneli** | Muhtar | Mahalle haritası, vatandaş adına bildirim girme |
| **Yönetim / İstatistik** | Admin | Birim performansı, ısı haritası, kategori dağılımı, ortalama çözüm süresi |

---

## 11. Ekip ve görev dağılımı

> İsimler grup kesinleşince doldurulacak.

| Rol | Kişi | Sorumluluklar |
|---|---|---|
| **Proje Lideri + Backend** | `[Ad Soyad]` | Jira'da sprintleri ve görevleri açar, sprint planlama ve retro toplantılarını yönetir; FastAPI iskeleti, kimlik doğrulama, olay iş akışı API'leri; PR onayları |
| **AI ve Veri Geliştiricisi** | `[Ad Soyad]` | Claude entegrasyonu, prompt ve şema tasarımı, görüntü ön işleme (EXIF, bulanıklaştırma), doğruluk test seti ve ölçümü |
| **Frontend Geliştiricisi** | `[Ad Soyad]` | React PWA, harita bileşenleri, vatandaş / operatör / saha ekranları, mobil uyum |
| **Veritabanı, DevOps ve Test** | `[Ad Soyad]` | PostgreSQL/PostGIS şeması, Alembic migrasyonları, mükerrer ve öncelik sorguları, Docker Compose, GitHub Actions, test yazımı |

**Toplantı düzeni:** Haftada 2 kısa stand-up (15 dk, çevrim içi). Sprint başında planlama (1 saat). Sprint sonunda demo + retro (1 saat).

---

## 12. Jira planı: epikler ve sprintler

**Jira proje anahtarı:** `KG` (görevler `KG-1`, `KG-2`... şeklinde numaralanır)
**Yöntem:** Scrum. Sprint süresi 2 hafta (Sprint 0 bir hafta). Tahmin birimi story point (1, 2, 3, 5, 8).

### Epikler

| Epik | Açıklama |
|---|---|
| KG-E1 Altyapı | Repo, Docker, CI, iskelet projeler |
| KG-E2 Kimlik ve roller | Kayıt, giriş, JWT, rol yetkileri |
| KG-E3 Bildirim alma | Fotoğraf yükleme, konum, ön işleme |
| KG-E4 AI sınıflandırma | Claude entegrasyonu, şema, hata yönetimi, doğruluk testi |
| KG-E5 Birleştirme ve öncelik | PostGIS sorguları, öncelik formülü |
| KG-E6 Operatör paneli | Kuyruk, harita, atama, düzeltme |
| KG-E7 Saha ve vatandaş takibi | Saha görevleri, durum güncelleme, takip ekranı |
| KG-E8 Raporlama | İstatistikler, ısı haritası, muhtar paneli |
| KG-E9 Test, dokümantasyon, sunum | Testler, README, sunum, demo verisi |

### Sprint planı

> Tarihler örnek olarak 7 Aralık 2026 başlangıcına göre verilmiştir. Akademik takvime göre kaydırılır.

| Sprint | Tarih | Hedef | Örnek görevler (sorumlu) | SP |
|---|---|---|---|---|
| **Sprint 0** | 7–13 Ara | Ortam hazır | Jira kurulumu, epikler (Lider) · GitHub repo, branch kuralları (Lider) · Docker Compose + PostGIS (DevOps) · FastAPI ve React iskeleti (Backend, Frontend) · CI pipeline (DevOps) | 13 |
| **Sprint 1** | 14–27 Ara | Bildirim veritabanına düşüyor | Veritabanı şeması + Alembic (DB) · Seed verisi (DB) · Kayıt/giriş/JWT (Backend) · Fotoğraf yükleme + EXIF/resize (AI) · Bildir ekranı + kamera + harita pini (Frontend) | 29 |
| **Sprint 2** | 28 Ara – 10 Oca | AI sınıflandırıyor, olaylar birleşiyor | Claude sınıflandırma servisi (AI) · Arka plan görevi + manual_review akışı (Backend) · ST_DWithin birleştirme (DB) · Öncelik formülü (DB) · Takip ekranı (Frontend) · **Ara sunum demosu** | 34 |
| **Sprint 3** | 11–24 Oca | Belediye tarafı çalışıyor | Operatör kuyruğu + harita (Frontend) · Atama, durum değiştirme, geçmiş (Backend) · Saha görevleri ekranı (Frontend) · Yüz/plaka bulanıklaştırma (AI) · Rol bazlı yetki testleri (Test) | 34 |
| **Sprint 4** | 25 Oca – 7 Şub | Ürün sunuma hazır | İstatistik + ısı haritası (Frontend, Backend) · Muhtar paneli (Frontend) · Doğruluk testi, 100 fotoğraf (AI) · Uçtan uca test, hata düzeltme (Test) · README, sunum, demo verisi (Lider) | 29 |

**Toplam:** yaklaşık 139 story point, 9 hafta.

### Örnek Jira görevi

```
Başlık : KG-14  Bildirim için Claude sınıflandırma servisini yaz
Tür    : Story        Epik: KG-E4        Sprint: Sprint 2        SP: 5
Atanan : AI ve Veri Geliştiricisi
Açıklama:
  Vatandaş olarak, fotoğrafımı yüklediğimde sorunumun doğru birime
  otomatik gitmesini istiyorum.
Kabul kriterleri:
  - services/ai_classifier.py, Classification şemasını döndürür
  - confidence < 0.6 ise olay manual_review durumuna geçer
  - API hatası veya refusal durumunda sistem çökmez, kayıt manual_review olur
  - pytest ile en az 3 test (mock'lu)
```

---

## 13. Git ve GitHub çalışma düzeni

- **Repo:** [github.com/bahabudak/kentgozu](https://github.com/bahabudak/kentgozu) (monorepo: `backend/` + `frontend/`)
- **Dallar:**
  - `main`: her zaman çalışan, sunulabilir sürüm. Doğrudan push kapalı.
  - `develop`: sprint içi entegrasyon dalı.
  - `feature/KG-14-ai-siniflandirma`: her Jira görevi için ayrı dal.
- **Commit mesajı:** Jira anahtarıyla başlar. Böylece Jira–GitHub entegrasyonu commit'leri göreve bağlar.
  `KG-14: Claude sınıflandırma servisi eklendi`
- **Pull Request kuralları:** En az 1 ekip arkadaşı onayı. CI (pytest + lint) yeşil olmalı. PR açıklamasında Jira linki bulunur.
- **Sprint sonu:** `develop` → `main` birleştirilir ve `v0.1`, `v0.2`... etiketi atılır.
- **Gizli bilgiler:** `ANTHROPIC_API_KEY`, veritabanı şifresi vb. `.env` dosyasındadır. `.env` dosyası `.gitignore`'dadır, repoya yalnızca `.env.example` girer.

---

## 14. Zamanlama, maliyet ve kazanç modeli

### 14.1 Zamanlama

| Aşama | Süre | Çıktı |
|---|---|---|
| Analiz ve MD dosyası | 1 hafta | Bu belge, Jira epikleri |
| Sprint 0–4 | 9 hafta | Çalışan ürün (MVP) |
| Ara sunum | Sprint 2 sonu | Bildirim → AI sınıflandırma → birleştirme demosu |
| Final sunum | Sprint 4 sonu | Uçtan uca demo, maliyet ve kazanç analizi |

### 14.2 Geliştirme maliyeti (tahmini)

Öğrenci projesi olduğu için gerçek ödeme yoktur. Aşağıdaki tablo, aynı işin piyasada yaptırılması durumundaki karşılığıdır.

| Kalem | Hesap | Tutar |
|---|---|---|
| Ekip emeği | 4 kişi × 9 hafta × 15 saat = 540 saat × 400 TL/saat (yeni mezun yazılımcı) | 216.000 TL |
| Claude API (geliştirme ve test) | ~2.000 test çağrısı × ~0,02 $ | ~40 $ ≈ 1.800 TL |
| Sunucu (test ortamı) | 3 ay × ~1.000 TL | 3.000 TL |
| Alan adı + SSL | Let's Encrypt ücretsiz, alan adı | ~500 TL |
| Jira, GitHub, Docker | Ücretsiz planlar (10 kişiye kadar) | 0 TL |
| **Toplam** | | **~221.000 TL** |

### 14.3 İşletme maliyeti (bir ilçe belediyesi için aylık)

Varsayım: ~300.000 nüfuslu ilçe, ayda ~3.000 bildirim, 1 $ ≈ 45 TL.

| Kalem | Hesap | Aylık |
|---|---|---|
| Sunucu (4 vCPU, 8 GB RAM, Türkiye'de veri merkezi) | | ~1.500 TL |
| Fotoğraf depolama (~100 GB) + yedekleme | | ~600 TL |
| Claude API | 3.000 bildirim × ~0,02 $ (fotoğraf ~1.600 + metin ~1.000 giriş token'ı × 4 $/1M; ~500 çıkış token'ı × 20 $/1M) | ~60 $ ≈ 2.700 TL |
| SMS bildirimleri (isteğe bağlı) | 3.000 × 0,30 TL | ~900 TL |
| **Toplam** | | **~5.700 TL/ay** |

> Bildirim başına AI maliyeti yaklaşık **1 TL**'dir. Bir çağrı merkezi personelinin aynı bildirimi okuyup yönlendirmesi ise birkaç dakika sürer.

### 14.4 Kazanç modeli: SaaS (aylık abonelik)

| Paket | Kime | Aylık ücret | İçerik |
|---|---|---|---|
| **Muhtar** | Mahalle muhtarlıkları | Ücretsiz (belediye aboneliğine dahil) | Muhtar paneli |
| **İlçe Standart** | Nüfusu 250.000'e kadar ilçe belediyeleri | 25.000 TL | 5 birim, 20 personel hesabı, ayda 5.000 bildirim |
| **İlçe Pro** | Büyük ilçe belediyeleri | 45.000 TL | Sınırsız birim, ayda 15.000 bildirim, raporlama, SMS |
| **Büyükşehir Kurumsal** | Büyükşehirler ve bağlı kuruluşlar (İZSU vb.) | Teklif usulü (150.000 TL+) | Çoklu ilçe, kurumlar arası yönlendirme, mevcut sistemlerle (CBS, Alo 153 çağrı merkezi) entegrasyon |
| **Kurulum + eğitim** | Tek seferlik | 50.000 TL | Veri aktarımı, personel eğitimi |

**Belediye açısından neden kârlı?**

- Bir çağrı merkezi personelinin işverene aylık maliyeti yaklaşık 40.000–45.000 TL'dir. Sistem, sınıflandırma ve yönlendirmeyi otomatikleştirerek **en az 2 personelin iş yükünü** karşılar. Bu, ayda ~80.000 TL tasarruf demektir. Standart paket bunun yaklaşık üçte biri fiyatındadır.
- Yanlış birime giden iş ve mükerrer saha ziyaretleri azalır. Bu, yakıt ve ekip zamanından tasarruf sağlar.
- Kritik olaylara (açık rögar gibi) hızlı müdahale, belediyenin hukuki tazminat riskini azaltır.

**Bizim açımızdan:**

- Bir ilçe müşterisinin maliyeti ~5.700 TL/ay, geliri 25.000 TL/ay → **brüt kâr marjı ~%77**.
- 4 kişilik ekibin maaş gideri ayda ~240.000 TL varsayılırsa, **başabaş noktası yaklaşık 13 ilçe belediyesidir**.
- Satış kanalı: Pilot belediyeyle ücretsiz 3 aylık deneme, ardından kamu ihale mevzuatı çerçevesinde doğrudan temin veya ihale.

---

## 15. Claude Code ile geliştirme adımları

Claude Code bu bölümdeki adımları **sırayla** uygular. Her adım ayrı bir Jira görevine ve ayrı bir Git dalına karşılık gelir. Bir adım bitmeden sonrakine geçilmez. Her adımın sonunda testler çalıştırılır.

1. **Repo ve ortam:** `git init`, `.gitignore`, `.env.example`, `docker-compose.yml` (servisler: `db` → `postgis/postgis:16-3.4`, `backend`, `frontend`). `CLAUDE.md` dosyasına bu projenin kısa kurallarını yaz (Türkçe arayüz metinleri, İngilizce kod isimleri, test zorunluluğu).
2. **Backend iskeleti:** FastAPI uygulaması, ayarlar (`pydantic-settings`), veritabanı oturumu, `/health` uç noktası, pytest kurulumu.
3. **Veritabanı:** Bölüm 6'daki şemayı SQLAlchemy + GeoAlchemy2 modelleri ve Alembic migrasyonu olarak oluştur. Seed betiği (birimler, kategoriler, örnek mahalleler, okul/hastane noktaları, demo kullanıcılar).
4. **Kimlik doğrulama:** Kayıt, giriş, JWT, rol kontrolü (`Depends(require_role(...))`).
5. **Bildirim alma:** `POST /reports` multipart; `image_utils.py` (EXIF'ten GPS, EXIF temizleme, 1568 px'e küçültme); dosyayı depoya kaydet.
6. **AI sınıflandırma:** `claude-api` skill'ini kullanarak Bölüm 7'deki servisi yaz. BackgroundTasks ile çalıştır. Testlerde Claude çağrısını mock'la.
7. **Birleştirme ve öncelik:** `dedup.py` ve `priority.py`. Bölüm 8'deki kurallar için birim testleri.
8. **Olay iş akışı API'leri:** Bölüm 9'daki uç noktalar, `issue_history` kaydı.
9. **Frontend iskeleti:** Vite + React + TS + Tailwind + Leaflet, giriş ekranı, rol bazlı yönlendirme, API istemcisi.
10. **Vatandaş ekranları:** Bildir (kamera + konum + pin), Bildirimlerim, Takip.
11. **Operatör ve saha ekranları:** Öncelik kuyruğu + harita, detay, atama, durum değiştirme, saha görevleri.
12. **Muhtar paneli ve istatistikler.**
13. **KVKK:** Yüz/plaka bulanıklaştırma (OpenCV), aydınlatma metni ekranı.
14. **Kalite:** GitHub Actions (ruff, pytest, frontend build), `/code-review` ve `/security-review` ile gözden geçirme.
15. **Demo verisi ve README:** İzmir'den 30–50 örnek bildirim ile dolu bir demo veritabanı. Kurulum talimatları:

```bash
cp .env.example .env    # ANTHROPIC_API_KEY ve DB şifresini doldur
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
# Backend: http://localhost:8000/docs   Frontend: http://localhost:5173
```

---

## 16. Kullanılan MCP'ler ve skill'ler

### Bu belge hazırlanırken kullanılanlar

| Araç | Türü | Ne için |
|---|---|---|
| Claude Code (masaüstü uygulaması) | Geliştirme aracı | Bu MD dosyasını oluşturmak |
| `claude-api` | Skill | Güncel Claude model adları, fiyatları ve Python SDK kullanımı (Bölüm 7 ve maliyet hesabı) |

### Geliştirme sırasında kullanılacaklar

| Araç | Türü | Ne için |
|---|---|---|
| **Atlassian (Jira) MCP** | MCP sunucusu | Claude Code'dan Jira'da epik, görev ve sprint oluşturmak; görev durumunu güncellemek |
| **GitHub MCP / `gh` CLI** | MCP sunucusu / CLI | Dal, PR ve issue işlemleri |
| **PostgreSQL MCP** | MCP sunucusu | Veritabanı şemasını ve PostGIS sorgularını Claude Code içinden incelemek |
| **Claude in Chrome / tarayıcı önizleme** | MCP | Frontend ekranlarını açıp test etmek, ekran görüntüsü almak |
| `claude-api` | Skill | Claude SDK kodunu doğru yazmak |
| `init` | Skill | `CLAUDE.md` oluşturmak |
| `code-review` | Skill | PR'ları hata açısından gözden geçirmek |
| `security-review` | Skill | Güvenlik açıklarını kontrol etmek (dosya yükleme, JWT, SQL) |
| `simplify` | Skill | Kod tekrarını ve gereksiz karmaşıklığı azaltmak |

> Bu tablo proje boyunca güncellenecek. Gerçekten kullanılmayan araçlar teslimden önce listeden çıkarılacak.

---

## 17. Güvenlik ve KVKK

- **Kişisel veri:** Fotoğraflarda yüz ve araç plakası olabilir. Fotoğraf kaydedilmeden ve AI'ye gönderilmeden **önce** yüzler ve plakalar bulanıklaştırılır, EXIF verisi silinir.
- **Yurt dışına aktarım:** Claude API yurt dışındaki sunucularda çalışır. Bu nedenle bildirim ekranında **aydınlatma metni** ve açık rıza onayı yer alır. AI'ye yalnızca bulanıklaştırılmış fotoğraf ve açıklama gider. Ad, telefon ve e-posta gönderilmez.
- **Veri saklama:** Fotoğraflar ve veritabanı Türkiye'deki sunucuda tutulur. Çözülen olayların fotoğrafları 2 yıl sonra silinir.
- **Uygulama güvenliği:** Şifreler bcrypt ile saklanır. Rol bazlı yetki uygulanır. Dosya yüklemede tür ve boyut kontrolü yapılır (yalnızca JPEG/PNG/HEIC, en fazla 10 MB). SQLAlchemy parametreli sorgular kullanılır. Bildirim uç noktasında kullanıcı başına hız sınırı vardır (spam önleme).

---

## 18. Sunum ve olası hoca soruları

### Demo senaryosu (5 dakika)

1. Telefondan açık bir rögar kapağı fotoğrafı yüklenir → takip kodu alınır.
2. Operatör panelinde olay **kırmızı / kritik** olarak en üstte görünür, Fen İşleri'ne atanmıştır.
3. Aynı noktadan ikinci bir bildirim yapılır → yeni olay açılmaz, mevcut olayın bildirim sayısı 2 olur ve önceliği yükselir.
4. Bir çöp konteyneri fotoğrafı yüklenir → Temizlik İşleri'ne, "orta" öncelikle düşer.
5. Saha ekibi olayı "çözüldü" yapar → vatandaşın takip ekranı güncellenir.
6. İstatistik ekranı ve ısı haritası gösterilir.

### Olası sorular ve kısa cevaplar

| Soru | Cevap |
|---|---|
| Neden PostGIS? Normal enlem/boylam sütunu yetmez mi? | Normal sütunlarla "50 metre içindeki kayıtlar" sorgusu her satır için mesafe hesaplar ve yavaştır. PostGIS'in `ST_DWithin` fonksiyonu GIST uzamsal indeksini kullanır, metre cinsinden doğru sonuç verir ve mahalle poligonu içinde mi gibi sorguları da yapabilir. |
| AI yanlış sınıflandırırsa ne olur? | Güven skoru düşükse kayıt manuel inceleme kuyruğuna düşer. Operatör AI kararını her zaman düzeltebilir. Ham AI çıktısı saklandığı için hatalar ölçülür ve prompt iyileştirilir. |
| Neden kendi modelinizi eğitmediniz? | Binlerce etiketli fotoğraf ve GPU gerekirdi. Claude hazır olarak hem görüntüyü hem Türkçe metni anlıyor. Ayrıca yeni bir kategori eklemek için yeniden eğitim gerekmiyor, sadece prompt ve şema güncelleniyor. |
| Claude API çökerse sistem durur mu? | Hayır. Bildirim önce kaydedilir, sınıflandırma arka planda yapılır. Hata olursa kayıt manuel inceleme kuyruğuna düşer. |
| Bildirim başına maliyet nedir? | Yaklaşık 0,02 $ (~1 TL). Ayda 3.000 bildirim ~2.700 TL eder. |
| Mükerrer kontrolünde neden 50 metre? | GPS hassasiyeti şehir içinde 5–20 metre civarındadır. Aynı çukuru farklı açılardan çeken kişiler birkaç on metre farklı konum gönderebilir. Kategori bazında ayarlanabilir: örneğin su patlağı için 100 m. |
| Aynı noktada iki farklı sorun varsa? | Birleştirme yalnızca **aynı kategori** için yapılır. Aynı noktadaki çukur ve çöp iki ayrı olay olur. |
| KVKK'yı nasıl sağlıyorsunuz? | Yüz/plaka bulanıklaştırma, EXIF silme, aydınlatma metni, AI'ye kişisel bilgi gönderilmemesi, Türkiye'de veri saklama (Bölüm 17). |
| Belediye neden para versin? | Çağrı merkezi iş yükünü ve yanlış yönlendirmeyi azaltıyor. Abonelik, tasarruf ettirdiği personel maliyetinden düşük (Bölüm 14.4). |
| Jira ve GitHub'ı nasıl bağladınız? | Dal adları ve commit mesajları Jira anahtarı (`KG-14`) içeriyor. Jira'nın GitHub entegrasyonu commit ve PR'ları göreve otomatik bağlıyor. |

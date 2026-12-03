-- KentGözü PostgreSQL Veritabanı Şeması
-- PROJE.md Bölüm 6 temel alınarak tek geliştirici başlangıcı için sadeleştirilmiştir.
-- Not: PostGIS eklentisi kurulduğunda en alttaki PostGIS indeks/kolon adımları açılabilir.

DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('citizen', 'operator', 'field', 'muhtar', 'admin');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE issue_status AS ENUM (
        'classifying',
        'manual_review',
        'open',
        'assigned',
        'in_progress',
        'resolved',
        'rejected'
    );
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- 1. Belediye birimleri ve dış kurumlar
CREATE TABLE IF NOT EXISTS departments (
    id          SERIAL PRIMARY KEY,
    code        VARCHAR(30) UNIQUE NOT NULL,       -- Örn: 'FEN', 'IZSU', 'PARK', 'TEMIZLIK'
    name        VARCHAR(120) NOT NULL,
    is_external BOOLEAN NOT NULL DEFAULT FALSE     -- İZSU, elektrik dağıtım vb.
);

-- 2. Sorun kategorileri ve varsayılan birimi
CREATE TABLE IF NOT EXISTS categories (
    id             SERIAL PRIMARY KEY,
    code           VARCHAR(40) UNIQUE NOT NULL,    -- Örn: 'OPEN_MANHOLE', 'POTHOLE'
    name           VARCHAR(120) NOT NULL,
    department_id  INT REFERENCES departments(id) ON DELETE SET NULL,
    base_urgency   SMALLINT NOT NULL DEFAULT 30 CHECK (base_urgency BETWEEN 0 AND 100),
    dedup_radius_m INT NOT NULL DEFAULT 50 CHECK (dedup_radius_m > 0)
);

-- 3. Mahalle sınırları/kayıtları (muhtar paneli ve raporlar için)
CREATE TABLE IF NOT EXISTS neighborhoods (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(120) NOT NULL,
    district VARCHAR(120) NOT NULL
);

-- 4. Kullanıcılar
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(200) UNIQUE NOT NULL,
    full_name       VARCHAR(120),
    phone           VARCHAR(20),
    password_hash   VARCHAR(200) NOT NULL,
    role            user_role NOT NULL DEFAULT 'citizen',
    department_id   INT REFERENCES departments(id) ON DELETE SET NULL,
    neighborhood_id INT REFERENCES neighborhoods(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. Saha ekipleri
CREATE TABLE IF NOT EXISTS teams (
    id            SERIAL PRIMARY KEY,
    department_id INT NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
    name          VARCHAR(120) NOT NULL
);

-- 6. Okul, hastane, kreş gibi hassas noktalar (öncelik bonusu için)
CREATE TABLE IF NOT EXISTS sensitive_places (
    id        SERIAL PRIMARY KEY,
    name      VARCHAR(200) NOT NULL,
    kind      VARCHAR(30) NOT NULL,                -- 'school', 'hospital', 'kindergarten'
    latitude  DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL
);

-- 7. OLAY (Issue): aynı konumdaki aynı tür bildirimlerin birleştirildiği tekil sorun
CREATE TABLE IF NOT EXISTS issues (
    id              SERIAL PRIMARY KEY,
    tracking_code   VARCHAR(16) UNIQUE NOT NULL,   -- Örn: 'KG-7F3K2A'
    category_id     INT REFERENCES categories(id) ON DELETE SET NULL,
    department_id   INT REFERENCES departments(id) ON DELETE SET NULL,
    neighborhood_id INT REFERENCES neighborhoods(id) ON DELETE SET NULL,
    team_id         INT REFERENCES teams(id) ON DELETE SET NULL,
    latitude        DOUBLE PRECISION NOT NULL,
    longitude       DOUBLE PRECISION NOT NULL,
    address_text    VARCHAR(300),
    title           VARCHAR(200),
    ai_summary      TEXT,
    ai_urgency      SMALLINT NOT NULL DEFAULT 30 CHECK (ai_urgency BETWEEN 0 AND 100),
    priority_score  SMALLINT NOT NULL DEFAULT 30 CHECK (priority_score BETWEEN 0 AND 100),
    report_count    INT NOT NULL DEFAULT 1 CHECK (report_count >= 1),
    status          issue_status NOT NULL DEFAULT 'open',
    resolved_photo  VARCHAR(300),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at     TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_issues_queue
    ON issues (department_id, status, priority_score DESC);
CREATE INDEX IF NOT EXISTS idx_issues_coords
    ON issues (latitude, longitude);

-- 8. BİLDİRİM (Report): vatandaşın/muhtarın tek bir gönderimi
CREATE TABLE IF NOT EXISTS reports (
    id            SERIAL PRIMARY KEY,
    issue_id      INT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    user_id       INT REFERENCES users(id) ON DELETE SET NULL,
    photo_path    VARCHAR(300),
    description   TEXT,
    latitude      DOUBLE PRECISION NOT NULL,
    longitude     DOUBLE PRECISION NOT NULL,
    ai_raw        JSONB,
    ai_confidence REAL CHECK (ai_confidence IS NULL OR (ai_confidence >= 0 AND ai_confidence <= 1)),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_reports_issue ON reports (issue_id);

-- 9. Durum ve öncelik değişiklik logları
CREATE TABLE IF NOT EXISTS issue_history (
    id           SERIAL PRIMARY KEY,
    issue_id     INT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    user_id      INT REFERENCES users(id) ON DELETE SET NULL,
    old_status   issue_status,
    new_status   issue_status,
    old_priority SMALLINT CHECK (old_priority IS NULL OR (old_priority BETWEEN 0 AND 100)),
    new_priority SMALLINT CHECK (new_priority IS NULL OR (new_priority BETWEEN 0 AND 100)),
    note         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_issue_history_issue ON issue_history (issue_id, created_at DESC);

-- Başlangıç verileri (Seed)
INSERT INTO departments (code, name, is_external) VALUES
    ('FEN', 'Fen İşleri Müdürlüğü', FALSE),
    ('IZSU', 'İZSU Genel Müdürlüğü', TRUE),
    ('PARK', 'Park ve Bahçeler Müdürlüğü', FALSE),
    ('TEMIZLIK', 'Temizlik İşleri Müdürlüğü', FALSE),
    ('ZABITA', 'Zabıta Müdürlüğü', FALSE),
    ('ULASIM', 'Ulaşım Hizmetleri', FALSE),
    ('ELEKTRIK', 'Elektrik Dağıtım Şirketi', TRUE)
ON CONFLICT (code) DO NOTHING;

INSERT INTO categories (code, name, department_id, base_urgency, dedup_radius_m) VALUES
    ('OPEN_MANHOLE', 'Açık / kırık rögar kapağı', (SELECT id FROM departments WHERE code = 'FEN'), 90, 50),
    ('WATER_PIPE_BURST', 'Su borusu patlağı', (SELECT id FROM departments WHERE code = 'IZSU'), 85, 100),
    ('SEWAGE_OVERFLOW', 'Kanalizasyon taşması', (SELECT id FROM departments WHERE code = 'IZSU'), 80, 75),
    ('FALLEN_TREE', 'Devrilmiş ağaç / kırık dal', (SELECT id FROM departments WHERE code = 'PARK'), 70, 50),
    ('TRAFFIC_SIGN', 'Hasarlı trafik levhası', (SELECT id FROM departments WHERE code = 'ULASIM'), 50, 50),
    ('POTHOLE', 'Yol çukuru / bozuk asfalt', (SELECT id FROM departments WHERE code = 'FEN'), 45, 50),
    ('GARBAGE_OVERFLOW', 'Taşan çöp konteyneri', (SELECT id FROM departments WHERE code = 'TEMIZLIK'), 40, 50),
    ('SIDEWALK_DAMAGE', 'Kırık kaldırım', (SELECT id FROM departments WHERE code = 'FEN'), 35, 50),
    ('ILLEGAL_DUMPING', 'Kaçak moloz / atık', (SELECT id FROM departments WHERE code = 'TEMIZLIK'), 35, 50),
    ('STREETLIGHT', 'Yanmayan sokak lambası', (SELECT id FROM departments WHERE code = 'ELEKTRIK'), 30, 50),
    ('PARK_EQUIPMENT', 'Kırık oyun parkı / bank', (SELECT id FROM departments WHERE code = 'PARK'), 30, 50),
    ('OTHER', 'Diğer', NULL, 20, 50)
ON CONFLICT (code) DO NOTHING;

-- ---------------------------------------------------------------------------
-- İleri aşama (PostGIS kurulduğunda ST_DWithin için):
-- CREATE EXTENSION IF NOT EXISTS postgis;
-- ALTER TABLE issues ADD COLUMN IF NOT EXISTS location geography(Point, 4326);
-- ALTER TABLE reports ADD COLUMN IF NOT EXISTS location geography(Point, 4326);
-- CREATE INDEX IF NOT EXISTS idx_issues_location ON issues USING GIST (location);
-- ---------------------------------------------------------------------------

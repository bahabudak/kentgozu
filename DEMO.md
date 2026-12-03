# KentGözü — Hızlı Başlangıç ve Demo Rehberi

Bu belge, KentGözü MVP'sini yerel ortamda tek komutla ayağa kaldırmak, test etmek ve örnek senaryoları göstermek için hazırlanmıştır.

---

## 1. Tek Komutla Ayağa Kaldırma

> İlk kurulum için `backend/.env` dosyasının (`DATABASE_URL=sqlite:///./kentgozu.db` veya PostgreSQL bağlantı adresi) hazır olduğundan emin olun.

**Windows (PowerShell):**
```powershell
cd backend; .\.venv\Scripts\uvicorn.exe app.main:app --reload
```

Sunucu açıldığında:
- **Web Arayüzü (Vatandaş + Yönetim Paneli):** http://127.0.0.1:8000/
- **Swagger API Dokümantasyonu:** http://127.0.0.1:8000/docs
- **Sağlık Kontrolü:** http://127.0.0.1:8000/health

---

## 2. Otomatik Testleri Çalıştırma

Sunucuyu ayrı bir terminalde açık bırakmadan tüm uç noktaları (`/` arayüz, `/health`, fotoğraf yükleme + `/uploads/...`, mükerrer birleştirme, öncelik puanı, durum güncelleme) test etmek için:

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -v
```

---

## 3. Örnek Demo Senaryoları (5 Dakika)

Web arayüzünde (`http://127.0.0.1:8000/`) sırasıyla aşağıdaki adımları izleyebilirsiniz:

### Senaryo A — Kritik Olay ve Fotoğraf Yükleme
1. **Vatandaş Bildirim** sekmesinde fotoğraf seçin.
2. Örnek metinlerden **Açık Rögar** butonuna tıklayın.
3. Hazır konumlardan **Konak İlkokulu (+10)** butonunu seçin (`38.4192, 27.1287`).
4. **Bildirimi Gönder** butonuna basın.
5. **Beklenen Sonuç:**
   - Takip kodu üretilir (`KG-XXXXXX`).
   - Kategori `Açık / kırık rögar kapağı`, birim `Fen İşleri Müdürlüğü` olarak atanır.
   - Öncelik puanı: `90 (AI/Kural) + 10 (Okul yakını) = 100 (Kritik)`.
   - Yüklenen fotoğraf `/uploads/...` adresi üzerinden önizlenir.

### Senaryo B — Mükerrer Bildirim Birleştirme (`merged: true`) ve Öncelik Artışı
1. Hazır konumlardan **Karşıyaka Çarşı** (`38.4557, 27.1103`) seçin ve **Yol Çukuru** örneğini gönderin → Öncelik puanı `45` olarak yeni olay açılır.
2. Enlemi `38.45578`, boylamı `27.11035` yapıp aynı sorun için ikinci bir yol çukuru bildirimi gönderin (50 m yarıçapı içinde).
3. **Beklenen Sonuç:**
   - Yeni olay açılmaz; `Mükerrer Kayıt Birleştirildi (Toplam 2 bildirim)` rozeti görünür (`merged: true`).
   - Aynı takip kodu üzerinden `duplicate_bonus: +5` eklenerek öncelik puanı **`45 → 50`** seviyesine yükselir.

### Senaryo C — Belediye Yönetim Paneli ve Durum Güncelleme
1. Üst sekmeden **Belediye Yönetim Paneli**'ne geçin.
2. Kritik olayın (`100` puan) listenin en üstünde olduğunu görün.
3. Kategori veya durum filtresiyle listeyi süzün.
4. Olay kartında durumu **`Sahada / İşlemde`** veya **`Çözüldü`** seçin, ekip atayın, kısa bir işlem notu yazıp **Güncelle** butonuna basın.
5. **Detay** butonuna tıklayarak ekli fotoğrafları ve durum/öncelik geçmişini (`issue_history`) görüntüleyin; ardından Vatandaş sekmesindeki **Takip Kodu ile Sorgula** alanından aynı kodu sorgulayarak güncel durumu doğrulayın.

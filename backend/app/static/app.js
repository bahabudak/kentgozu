const API_BASE = "/api/v1";

const STATUS_LABELS = {
  classifying: "Sınıflandırılıyor",
  manual_review: "Manuel İnceleme",
  open: "Açık",
  assigned: "Atandı",
  in_progress: "Sahada / İşlemde",
  resolved: "Çözüldü",
  rejected: "Reddedildi",
};

const LEVEL_LABELS = {
  kritik: "Kritik",
  yuksek: "Yüksek",
  orta: "Orta",
  dusuk: "Düşük",
};

const state = {
  departmentsById: new Map(),
  categoriesById: new Map(),
  teams: [],
};

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 3200);
}

function formatDate(iso) {
  if (!iso) return "-";
  return new Date(iso).toLocaleString("tr-TR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function priorityLevel(score, explicit) {
  if (explicit) return explicit;
  if (score >= 80) return "kritik";
  if (score >= 60) return "yuksek";
  if (score >= 30) return "orta";
  return "dusuk";
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const active = btn.dataset.tab === tabName;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabName}`);
  });
  if (tabName === "admin") {
    loadIssues();
  }
}

async function loadReferenceData() {
  const [deptsRes, catsRes, teamsRes] = await Promise.all([
    fetch(`${API_BASE}/departments`),
    fetch(`${API_BASE}/categories`),
    fetch(`${API_BASE}/teams`),
  ]);

  const [departments, categories, teams] = await Promise.all([
    deptsRes.json(),
    catsRes.json(),
    teamsRes.json(),
  ]);

  departments.forEach((d) => state.departmentsById.set(d.id, d));
  categories.forEach((c) => state.categoriesById.set(c.id, c));
  state.teams = teams;

  const hintSelect = document.getElementById("category_hint");
  const filterCategory = document.getElementById("filter-category");
  categories.forEach((cat) => {
    const opt1 = document.createElement("option");
    opt1.value = cat.code;
    opt1.textContent = cat.name;
    hintSelect.appendChild(opt1);

    const opt2 = document.createElement("option");
    opt2.value = String(cat.id);
    opt2.textContent = cat.name;
    filterCategory.appendChild(opt2);
  });
}

function setupCitizenForm() {
  const form = document.getElementById("report-form");
  const photoInput = document.getElementById("photo");
  const previewWrap = document.getElementById("photo-preview-wrap");
  const previewImg = document.getElementById("photo-preview");
  const uploadLabel = document.getElementById("upload-label");
  const clearPhotoBtn = document.getElementById("clear-photo-btn");

  photoInput.addEventListener("change", () => {
    const file = photoInput.files?.[0];
    if (!file) {
      previewWrap.classList.add("hidden");
      uploadLabel.textContent = "Fotoğraf seçin veya kamerayla çekin (JPEG, PNG, WEBP, HEIC)";
      return;
    }
    uploadLabel.textContent = `Seçilen dosya: ${file.name}`;
    previewImg.src = URL.createObjectURL(file);
    previewWrap.classList.remove("hidden");
  });

  clearPhotoBtn.addEventListener("click", () => {
    photoInput.value = "";
    previewWrap.classList.add("hidden");
    uploadLabel.textContent = "Fotoğraf seçin veya kamerayla çekin (JPEG, PNG, WEBP, HEIC)";
  });

  document.querySelectorAll("[data-sample-text]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("description").value = btn.dataset.sampleText;
    });
  });

  document.querySelectorAll("[data-lat]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("latitude").value = btn.dataset.lat;
      document.getElementById("longitude").value = btn.dataset.lon;
      document.getElementById("address_text").value = btn.dataset.addr || "";
    });
  });

  document.getElementById("gps-btn").addEventListener("click", () => {
    if (!navigator.geolocation) {
      showToast("Tarayıcınız konum özelliğini desteklemiyor.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        document.getElementById("latitude").value = pos.coords.latitude.toFixed(6);
        document.getElementById("longitude").value = pos.coords.longitude.toFixed(6);
        showToast("Konum GPS'ten alındı.");
      },
      () => showToast("Konum izni alınamadı, hazır konumları kullanabilirsiniz.")
    );
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("submit-report-btn");
    submitBtn.disabled = true;
    submitBtn.textContent = "Gönderiliyor...";

    try {
      const formData = new FormData();
      formData.append("latitude", document.getElementById("latitude").value);
      formData.append("longitude", document.getElementById("longitude").value);
      formData.append("description", document.getElementById("description").value);

      const address = document.getElementById("address_text").value.trim();
      if (address) formData.append("address_text", address);

      const hint = document.getElementById("category_hint").value;
      if (hint) formData.append("category_hint", hint);

      const file = photoInput.files?.[0];
      if (file) formData.append("photo", file);

      const res = await fetch(`${API_BASE}/reports`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Bildirim gönderilemedi.");
      }

      renderReportResult(data);
      document.getElementById("track-code-input").value = data.issue.tracking_code;
      showToast(`Bildirim kaydedildi: ${data.issue.tracking_code}`);
    } catch (err) {
      showToast(err.message);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Bildirimi Gönder";
    }
  });
}

function renderReportResult(data) {
  const { issue, report, classification, priority_breakdown: pb, merged } = data;
  const dept = state.departmentsById.get(issue.department_id);
  const cat = state.categoriesById.get(issue.category_id);
  const level = priorityLevel(issue.priority_score, issue.priority_level);

  const mergedBadge = merged
    ? `<span class="pill pill-merged">Mükerrer Kayıt Birleştirildi (Toplam ${issue.report_count} bildirim)</span>`
    : `<span class="pill pill-success">Yeni Olay Oluşturuldu</span>`;

  const photoHtml = report?.photo_path
    ? `<div class="result-photo">
         <a href="${escapeHtml(report.photo_path)}" target="_blank" rel="noopener">
           <img src="${escapeHtml(report.photo_path)}" alt="Yüklenen bildirim fotoğrafı" />
         </a>
         <span class="muted">Dosya: <code>${escapeHtml(report.photo_path)}</code></span>
       </div>`
    : "";

  const container = document.getElementById("report-result-body");
  container.classList.remove("empty-state");
  container.innerHTML = `
    <div class="result-summary">
      <div class="tracking-banner">
        <div>
          <small class="muted">Takip Kodunuz</small>
          <div class="tracking-code">${escapeHtml(issue.tracking_code)}</div>
        </div>
        ${mergedBadge}
      </div>

      ${photoHtml}

      <div class="kv-grid">
        <div class="kv-item">
          <span>Sorumlu Birim</span>
          <strong>${escapeHtml(dept ? dept.name : "Manuel İnceleme")}</strong>
        </div>
        <div class="kv-item">
          <span>Kategori</span>
          <strong>${escapeHtml(cat ? cat.name : classification.category_code)}</strong>
        </div>
        <div class="kv-item">
          <span>Öncelik Puanı</span>
          <strong>
            <span class="pill priority-${level}">
              ${issue.priority_score} / 100 (${LEVEL_LABELS[level] || level})
            </span>
          </strong>
        </div>
        <div class="kv-item">
          <span>Olay Durumu</span>
          <strong>${escapeHtml(STATUS_LABELS[issue.status] || issue.status)}</strong>
        </div>
      </div>

      <div class="breakdown">
        <strong>Puan Dökümü:</strong>
        AI Aciliyeti (${pb.ai_urgency}) +
        Mükerrer Bonusu (${pb.duplicate_bonus}) +
        Hassas Nokta (${pb.sensitive_place_bonus}) +
        Bekleme (${pb.age_bonus}) = <strong>${pb.total_score}</strong>
      </div>
    </div>
  `;
}

function setupTrackForm() {
  const form = document.getElementById("track-form");
  const resultBox = document.getElementById("track-result");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const code = document.getElementById("track-code-input").value.trim().toUpperCase();
    if (!code) return;

    try {
      const res = await fetch(`${API_BASE}/track/${encodeURIComponent(code)}`);
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Takip kodu bulunamadı.");
      }

      const dept = state.departmentsById.get(data.department_id);
      const level = priorityLevel(data.priority_score, data.priority_level);

      resultBox.classList.remove("hidden");
      resultBox.innerHTML = `
        <strong>${escapeHtml(data.tracking_code)} — ${escapeHtml(data.title || "Olay")}</strong>
        <p style="margin:6px 0;">
          Durum: <strong>${escapeHtml(STATUS_LABELS[data.status] || data.status)}</strong> ·
          Birim: <strong>${escapeHtml(dept ? dept.name : "Atanmadı")}</strong> ·
          Öncelik: <span class="pill priority-${level}">${data.priority_score}/100</span>
        </p>
        <p class="muted" style="margin:0;">
          Bildirim sayısı: ${data.report_count} · Son işlem: ${formatDate(data.updated_at)}
        </p>
      `;
    } catch (err) {
      resultBox.classList.remove("hidden");
      resultBox.innerHTML = `<span style="color:#b91c1c;">${escapeHtml(err.message)}</span>`;
    }
  });
}

async function loadIssues() {
  const listEl = document.getElementById("issues-list");
  const categoryId = document.getElementById("filter-category").value;
  const statusFilter = document.getElementById("filter-status").value;

  const params = new URLSearchParams();
  if (categoryId) params.set("category_id", categoryId);
  if (statusFilter) params.set("status", statusFilter);

  const query = params.toString() ? `?${params.toString()}` : "";
  const res = await fetch(`${API_BASE}/issues${query}`);
  const issues = await res.json();

  updateStats(issues);

  if (!issues.length) {
    listEl.innerHTML = `<div class="empty-state">Seçili filtrelere uygun olay bulunamadı.</div>`;
    return;
  }

  listEl.innerHTML = issues.map(renderIssueCard).join("");
  bindIssueControls();
}

function updateStats(issues) {
  const critical = issues.filter((i) => i.priority_score >= 80).length;
  const active = issues.filter((i) => !["resolved", "rejected"].includes(i.status)).length;
  const resolved = issues.filter((i) => i.status === "resolved").length;

  document.getElementById("stat-total").textContent = String(issues.length);
  document.getElementById("stat-critical").textContent = String(critical);
  document.getElementById("stat-active").textContent = String(active);
  document.getElementById("stat-resolved").textContent = String(resolved);
}

function renderIssueCard(issue) {
  const level = priorityLevel(issue.priority_score, issue.priority_level);
  const dept = state.departmentsById.get(issue.department_id);
  const cat = state.categoriesById.get(issue.category_id);

  const statusOptions = ["open", "manual_review", "assigned", "in_progress", "resolved", "rejected"]
    .map(
      (s) =>
        `<option value="${s}" ${issue.status === s ? "selected" : ""}>${escapeHtml(STATUS_LABELS[s] || s)}</option>`
    )
    .join("");

  const teamOptions = [
    `<option value="">Ekip Seçin</option>`,
    ...state.teams.map(
      (t) => `<option value="${t.id}" ${issue.team_id === t.id ? "selected" : ""}>${escapeHtml(t.name)}</option>`
    ),
  ].join("");

  return `
    <article class="issue-card is-${level}" data-issue-id="${issue.id}">
      <div class="issue-top">
        <div class="issue-main">
          <div class="score-box priority-${level}">
            <span>${issue.priority_score}</span>
            <small>${LEVEL_LABELS[level] || level}</small>
          </div>
          <div>
            <div class="issue-title-row">
              <h3>${escapeHtml(issue.title || "Başlıksız Olay")}</h3>
              <span class="pill pill-info">${escapeHtml(issue.tracking_code)}</span>
              <span class="pill priority-${level}">${escapeHtml(STATUS_LABELS[issue.status] || issue.status)}</span>
            </div>
            <div class="issue-meta">
              <strong>${escapeHtml(dept ? dept.name : "Birim Atanmadı")}</strong> ·
              ${escapeHtml(cat ? cat.name : "Kategori Yok")} ·
              ${issue.report_count} bildirim ·
              ${escapeHtml(issue.address_text || `${issue.latitude.toFixed(4)}, ${issue.longitude.toFixed(4)}`)} ·
              ${formatDate(issue.created_at)}
            </div>
            ${issue.ai_summary ? `<p class="issue-summary">${escapeHtml(issue.ai_summary)}</p>` : ""}
          </div>
        </div>
      </div>

      <div class="issue-controls">
        <select class="status-select" aria-label="Durum seç">
          ${statusOptions}
        </select>
        <select class="team-select" aria-label="Ekip seç">
          ${teamOptions}
        </select>
        <input class="note-input" type="text" placeholder="İşlem notu (isteğe bağlı)" />
        <button type="button" class="btn btn-secondary btn-sm detail-issue-btn">Detay</button>
        <button type="button" class="btn btn-primary btn-sm save-issue-btn">Güncelle</button>
      </div>
      <div class="issue-detail-box hidden"></div>
    </article>
  `;
}

function bindIssueControls() {
  document.querySelectorAll(".detail-issue-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const card = btn.closest(".issue-card");
      const issueId = card.dataset.issueId;
      const box = card.querySelector(".issue-detail-box");

      if (!box.classList.contains("hidden")) {
        box.classList.add("hidden");
        return;
      }

      box.classList.remove("hidden");
      box.innerHTML = `<span class="muted">Yükleniyor...</span>`;
      const res = await fetch(`${API_BASE}/issues/${issueId}`);
      const detail = await res.json();

      const photos = (detail.reports || [])
        .filter((r) => r.photo_path)
        .map(
          (r) =>
            `<a href="${escapeHtml(r.photo_path)}" target="_blank" rel="noopener">
               <img src="${escapeHtml(r.photo_path)}" alt="Bildirim fotoğrafı" />
             </a>`
        )
        .join("");

      const historyItems = (detail.history || [])
        .map(
          (h) =>
            `<li>${formatDate(h.created_at)} · ${escapeHtml(STATUS_LABELS[h.new_status] || h.new_status || "-")} (Öncelik: ${h.new_priority ?? "-"})${h.note ? ` — ${escapeHtml(h.note)}` : ""}</li>`
        )
        .join("");

      box.innerHTML = `
        ${photos ? `<div class="detail-photos">${photos}</div>` : `<p class="muted" style="margin:0 0 6px;">Bu olaya bağlı fotoğraf bulunmuyor.</p>`}
        <strong style="font-size:0.82rem;">İşlem &amp; Öncelik Geçmişi</strong>
        <ul class="history-list">${historyItems}</ul>
      `;
    });
  });

  document.querySelectorAll(".save-issue-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const card = btn.closest(".issue-card");
      const issueId = card.dataset.issueId;
      const newStatus = card.querySelector(".status-select").value;
      const teamVal = card.querySelector(".team-select").value;
      const note = card.querySelector(".note-input").value.trim();

      btn.disabled = true;
      btn.textContent = "Kaydediliyor...";
      try {
        const body = { status: newStatus };
        if (teamVal) body.team_id = Number(teamVal);
        if (note) body.note = note;

        const res = await fetch(`${API_BASE}/issues/${issueId}/status`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || "Durum güncellenemedi.");
        }
        showToast(`${data.tracking_code} güncellendi (${STATUS_LABELS[data.status] || data.status}).`);
        await loadIssues();
      } catch (err) {
        showToast(err.message);
        btn.disabled = false;
        btn.textContent = "Güncelle";
      }
    });
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.getElementById("filter-category").addEventListener("change", loadIssues);
  document.getElementById("filter-status").addEventListener("change", loadIssues);
  document.getElementById("refresh-issues-btn").addEventListener("click", loadIssues);

  await loadReferenceData();
  setupCitizenForm();
  setupTrackForm();
});

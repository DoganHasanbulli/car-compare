/**
 * AI destekli (Groq birincil / Gemini yedek) Sıfır Girişli Otomatik Araç Ekleme
 * ve Önizlemeli Manuel Araç Ekleme modalını yönetir.
 */
const AddCarManager = {
    /**
     * Olay dinleyicilerini (event listeners) bağlar.
     */
    init() {
        const openBtn = document.getElementById("open-add-car-btn");
        const closeBtn = document.getElementById("close-add-car-btn");
        const cancelBtn = document.getElementById("cancel-add-car-btn");
        const overlay = document.getElementById("add-car-overlay");
        const quickAddBtn = document.getElementById("ai-quick-add-btn");
        const autofillBtn = document.getElementById("ai-autofill-btn");
        const addIssueBtn = document.getElementById("add-issue-row-btn");
        const form = document.getElementById("add-car-form");

        if (!openBtn || !form) return;

        openBtn.addEventListener("click", () => this.openModal());
        closeBtn.addEventListener("click", () => this.closeModal());
        cancelBtn.addEventListener("click", () => this.closeModal());
        overlay.addEventListener("click", () => this.closeModal());

        quickAddBtn.addEventListener("click", () => this.handleAiQuickAdd());
        autofillBtn.addEventListener("click", () => this.handleAiAutofill());
        addIssueBtn.addEventListener("click", () => this.appendIssueRow());
        form.addEventListener("submit", (event) => this.handleSubmit(event));

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") this.closeModal();
        });
    },

    /**
     * Modalı açar ve aktif AI motoru durumunu (Groq / Gemini) üst rozette gösterir.
     */
    async openModal() {
        document.getElementById("add-car-modal").classList.remove("hidden");
        document.body.style.overflow = "hidden";

        const issuesList = document.getElementById("add-issues-list");
        if (issuesList.children.length === 0) {
            this.appendIssueRow();
        }

        const pill = document.getElementById("ai-provider-pill");
        if (pill) {
            const status = await CarAPI.fetchSystemStatus();
            if (status.ai_provider === "groq") {
                pill.textContent = "⚡ Groq AI Aktif";
                pill.className = "ai-provider-pill is-ready";
            } else if (status.ai_provider === "gemini") {
                pill.textContent = "✦ Gemini AI Aktif";
                pill.className = "ai-provider-pill is-ready";
            } else {
                pill.textContent = "AI Anahtarı Bekleniyor (.env)";
                pill.className = "ai-provider-pill";
            }
        }
    },

    /**
     * Modalı kapatır.
     */
    closeModal() {
        document.getElementById("add-car-modal").classList.add("hidden");
        document.body.style.overflow = "";
    },

    /**
     * Yeni bir kronik sorun giriş satırı ekler.
     */
    appendIssueRow(title = "", description = "", severity = "Orta") {
        const list = document.getElementById("add-issues-list");
        const row = document.createElement("div");
        row.className = "issue-form-row";
        row.innerHTML = `
            <input type="text" class="input-field issue-title-in" placeholder="Sorun başlığı" value="${title.replace(/"/g, "&quot;")}">
            <select class="input-field issue-sev-in">
                <option value="Düşük" ${severity === "Düşük" ? "selected" : ""}>Düşük</option>
                <option value="Orta" ${severity === "Orta" ? "selected" : ""}>Orta</option>
                <option value="Yüksek" ${severity === "Yüksek" ? "selected" : ""}>Yüksek</option>
            </select>
            <input type="text" class="input-field issue-desc-in" placeholder="Kısa açıklama" value="${description.replace(/"/g, "&quot;")}">
            <button type="button" class="btn btn-ghost btn-xs remove-issue-btn" aria-label="Sil">&times;</button>
        `;
        row.querySelector(".remove-issue-btn").addEventListener("click", () => row.remove());
        list.appendChild(row);
    },

    /**
     * SIFIR GİRİŞLİ AKIŞ: Sadece Marka, Model ve Yıl ile AI + Wikimedia üzerinden
     * tüm teknik verileri ve doğrulanmış fotoğrafı çekip aracı tek tıkla ekler.
     */
    async handleAiQuickAdd() {
        const brand = document.getElementById("add-brand").value.trim();
        const model = document.getElementById("add-model").value.trim();
        const year = Number(document.getElementById("add-year").value);
        const statusEl = document.getElementById("ai-status-msg");
        const btn = document.getElementById("ai-quick-add-btn");

        if (!brand || !model || !year) {
            statusEl.textContent = "Lütfen önce marka, model ve üretim yılını girin.";
            return;
        }

        btn.disabled = true;
        btn.textContent = "AI Verileri & Fotoğrafı Hazırlıyor...";
        statusEl.textContent = "Groq/Gemini AI fabrika verilerini, Wikimedia ise kasa fotoğrafını doğruluyor...";

        try {
            const adminToken = localStorage.getItem("otokiyas-admin-token") || "";
            const res = await CarAPI.aiQuickAddCar(brand, model, year, adminToken);

            this.closeModal();
            document.getElementById("add-car-form").reset();
            document.getElementById("add-photo-candidates").innerHTML = "";
            statusEl.textContent = "";

            if (window.CatalogManager) {
                await window.CatalogManager.loadCars(true);
            }
            alert(res.message);
        } catch (error) {
            statusEl.textContent = error.message;
        } finally {
            btn.disabled = false;
            btn.textContent = "⚡ Tek Tıkla AI ile Otomatik Ekle";
        }
    },

    /**
     * ÖNİZLEME AKIŞI: Form alanlarını AI ile doldurur ve 4 doğrulanmış fotoğraf adayını gösterir.
     */
    async handleAiAutofill() {
        const brand = document.getElementById("add-brand").value.trim();
        const model = document.getElementById("add-model").value.trim();
        const year = Number(document.getElementById("add-year").value);
        const statusEl = document.getElementById("ai-status-msg");
        const btn = document.getElementById("ai-autofill-btn");

        if (!brand || !model || !year) {
            statusEl.textContent = "Önce marka, model ve üretim yılı girin.";
            return;
        }

        btn.disabled = true;
        btn.textContent = "Aranıyor...";
        statusEl.textContent = "Teknik veriler ve yıl doğrulamalı fotoğraflar taranıyor...";

        try {
            const data = await CarAPI.aiAutofillCar(brand, model, year);

            if (data.ai_used && data.profile) {
                const p = data.profile;
                if (p.trim_type) document.getElementById("add-trim").value = p.trim_type;
                if (p.horsepower) document.getElementById("add-hp").value = p.horsepower;
                if (p.top_speed) document.getElementById("add-speed").value = p.top_speed;
                if (p.zero_to_hundred) document.getElementById("add-z100").value = p.zero_to_hundred;
                if (p.fuel_consumption) document.getElementById("add-fuel").value = p.fuel_consumption;
                if (p.price) document.getElementById("add-price").value = p.price;
                if (p.generation_code) document.getElementById("add-gen-code").value = p.generation_code;
                if (p.image_search_query) document.getElementById("add-img-query").value = p.image_search_query;

                const issuesList = document.getElementById("add-issues-list");
                issuesList.innerHTML = "";
                if (Array.isArray(p.chronic_issues) && p.chronic_issues.length > 0) {
                    p.chronic_issues.forEach((iss) => {
                        this.appendIssueRow(iss.title || "", iss.description || "", iss.severity || "Orta");
                    });
                } else {
                    this.appendIssueRow();
                }
                const engineName = data.provider === "groq" ? "Groq AI" : "Gemini AI";
                statusEl.textContent = `${engineName} verileri doldurdu (${p.generation_code || year}). Fotoğraf seçip kaydedebilirsiniz.`;
            } else {
                statusEl.textContent = data.note || "Fotoğraf adayları bulundu, teknik verileri doldurun.";
            }

            this.renderPhotoCandidates(data.image_candidates || []);
        } catch (error) {
            statusEl.textContent = error.message;
        } finally {
            btn.disabled = false;
            btn.textContent = "✦ Formu Doldur & Önizle";
        }
    },

    /**
     * Doğrulanmış fotoğraf adaylarını tıklanabilir ızgarada gösterir.
     */
    renderPhotoCandidates(candidates) {
        const container = document.getElementById("add-photo-candidates");
        const urlInput = document.getElementById("add-image-url");
        container.innerHTML = "";

        if (!candidates.length) {
            container.innerHTML = `<p class="muted-hint">Otomatik eşleşen fotoğraf bulunamadı. Aşağıya özel URL yapıştırabilirsiniz.</p>`;
            return;
        }

        candidates.forEach((cand, idx) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = `photo-cand-card ${idx === 0 ? "is-chosen" : ""}`;
            btn.innerHTML = `
                <img src="${cand.url}" alt="${cand.title}" loading="lazy">
                <span class="photo-cand-score">Eşleşme: ${cand.score}</span>
            `;
            btn.addEventListener("click", () => {
                container.querySelectorAll(".photo-cand-card").forEach((c) => c.classList.remove("is-chosen"));
                btn.classList.add("is-chosen");
                urlInput.value = cand.url;
            });
            container.appendChild(btn);

            if (idx === 0) {
                urlInput.value = cand.url;
            }
        });
    },

    /**
     * Manuel/Önizlemeli kaydı Mantık Kalkanından geçirerek API'ye gönderir.
     */
    async handleSubmit(event) {
        event.preventDefault();
        const submitBtn = document.getElementById("submit-add-car-btn");

        const chronicIssues = [];
        document.querySelectorAll("#add-issues-list .issue-form-row").forEach((row) => {
            const title = row.querySelector(".issue-title-in").value.trim();
            const description = row.querySelector(".issue-desc-in").value.trim();
            const severity = row.querySelector(".issue-sev-in").value;
            if (title && description) {
                chronicIssues.push({ title, description, severity });
            }
        });

        const payload = {
            brand: document.getElementById("add-brand").value.trim(),
            model: document.getElementById("add-model").value.trim(),
            year: Number(document.getElementById("add-year").value),
            trim_type: document.getElementById("add-trim").value,
            horsepower: Number(document.getElementById("add-hp").value),
            top_speed: Number(document.getElementById("add-speed").value),
            zero_to_hundred: Number(document.getElementById("add-z100").value),
            fuel_consumption: Number(document.getElementById("add-fuel").value),
            price: Number(document.getElementById("add-price").value),
            selected_image_url: document.getElementById("add-image-url").value.trim(),
            generation_code: document.getElementById("add-gen-code").value.trim(),
            image_search_query: document.getElementById("add-img-query").value.trim(),
            chronic_issues: chronicIssues,
        };

        submitBtn.disabled = true;
        submitBtn.textContent = "Kontrol Ediliyor...";

        try {
            const adminToken = localStorage.getItem("otokiyas-admin-token") || "";
            const res = await CarAPI.createCar(payload, adminToken);
            this.closeModal();
            document.getElementById("add-car-form").reset();
            document.getElementById("add-photo-candidates").innerHTML = "";
            document.getElementById("ai-status-msg").textContent = "";

            if (window.CatalogManager) {
                await window.CatalogManager.loadCars(true);
            }
            alert(res.message);
        } catch (error) {
            alert(error.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = "Manuel Kaydı Onaya Gönder";
        }
    },
};

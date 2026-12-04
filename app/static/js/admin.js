/**
 * Yönetici (Admin) Onay Kuyruğu ve Topluluk Hata/Fiyat Bildirim Panelini yönetir.
 */
const AdminManager = {
    token: "",
    activeTab: "queue",
    studioItems: [],
    selectedStudioSlug: "",
    studioOnlyMissing: false,

    /**
     * Olay dinleyicilerini bağlar ve kayıtlı yönetici anahtarı varsa yükler.
     */
    init() {
        const openBtn = document.getElementById("open-admin-btn");
        const closeBtn = document.getElementById("close-admin-btn");
        const overlay = document.getElementById("admin-modal-overlay");
        const loginBtn = document.getElementById("admin-login-btn");
        const refreshBtn = document.getElementById("admin-refresh-btn");
        const logoutBtn = document.getElementById("admin-logout-btn");

        if (!openBtn) return;

        this.token = localStorage.getItem("otokiyas-admin-token") || "";

        openBtn.addEventListener("click", () => this.openModal());
        closeBtn.addEventListener("click", () => this.closeModal());
        overlay.addEventListener("click", () => this.closeModal());
        loginBtn.addEventListener("click", () => this.handleLogin());
        refreshBtn.addEventListener("click", () => this.loadDashboard());
        logoutBtn.addEventListener("click", () => this.handleLogout());

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") this.closeModal();
        });

        // Admin alt sekmeleri (Onay Kuyruğu / Kasa Fotoğraf Stüdyosu)
        document.querySelectorAll(".admin-tab-btn").forEach((btn) => {
            btn.addEventListener("click", () => this.switchAdminTab(btn.dataset.adminTab));
        });

        // Stüdyo arama ve 'Sadece Eksikler' filtresi
        const studioSearch = document.getElementById("studio-search-input");
        const onlyMissingBtn = document.getElementById("studio-only-missing-btn");
        if (studioSearch) {
            studioSearch.addEventListener("input", () => this.renderStudioGrid());
        }
        if (onlyMissingBtn) {
            onlyMissingBtn.addEventListener("click", () => {
                this.studioOnlyMissing = !this.studioOnlyMissing;
                onlyMissingBtn.classList.toggle("btn-primary", this.studioOnlyMissing);
                onlyMissingBtn.classList.toggle("btn-secondary", !this.studioOnlyMissing);
                this.renderStudioGrid();
            });
        }

        // Ctrl + V (Panodan Yapıştır) ile seçili kasa fotoğrafını anında değiştirme
        document.addEventListener("paste", (event) => this.handleStudioPaste(event));
    },

    switchAdminTab(tabName) {
        this.activeTab = tabName;
        document.querySelectorAll(".admin-tab-btn").forEach((b) => {
            b.classList.toggle("is-active", b.dataset.adminTab === tabName);
        });
        document.getElementById("admin-tab-queue").classList.toggle("hidden", tabName !== "queue");
        document.getElementById("admin-tab-studio").classList.toggle("hidden", tabName !== "studio");
        if (tabName === "studio" && this.token) {
            this.loadPhotoStudio();
        }
    },

    async loadPhotoStudio() {
        const statusEl = document.getElementById("studio-status-text");
        if (statusEl) statusEl.textContent = "Kasa listesi yükleniyor...";
        try {
            const data = await CarAPI.fetchAdminPhotoStudio(this.token);
            this.studioItems = data.items || [];
            const pill = document.getElementById("studio-stats-pill");
            if (pill) {
                pill.textContent = `${data.stats.ready}/${data.stats.total} Hazır (${data.stats.missing} Eksik)`;
            }
            if (statusEl) {
                statusEl.textContent = "Tüm görseller otomatik 800×450 WebP yapılır ve o kasanın tüm yılları anında güncellenir.";
            }
            this.renderStudioGrid();
        } catch (err) {
            if (statusEl) statusEl.textContent = err.message;
        }
    },

    renderStudioGrid() {
        const grid = document.getElementById("studio-grid");
        if (!grid) return;
        const q = (document.getElementById("studio-search-input")?.value || "").trim().toLowerCase();

        const filtered = this.studioItems.filter((item) => {
            if (this.studioOnlyMissing && item.has_real_photo) return false;
            if (!q) return true;
            return (
                item.brand.toLowerCase().includes(q) ||
                item.model.toLowerCase().includes(q) ||
                item.generation_code.toLowerCase().includes(q)
            );
        });

        grid.innerHTML = "";
        if (!filtered.length) {
            grid.innerHTML = `<p class="muted-hint">Eşleşen kasa bulunamadı.</p>`;
            return;
        }

        filtered.forEach((item) => {
            const card = document.createElement("div");
            card.className = `studio-card ${this.selectedStudioSlug === item.slug_key ? "is-selected" : ""}`;
            card.innerHTML = `
                <div class="studio-thumb-wrap">
                    <img src="${SecurityUtils.safeUrl(item.image_url)}" alt="${SecurityUtils.escapeHtml(item.model)}" loading="lazy">
                    <span class="studio-fmt-badge ${item.has_real_photo ? "is-ok" : "is-miss"}">
                        ${item.has_real_photo ? item.format.toUpperCase() : "EKSİK"}
                    </span>
                </div>
                <div class="studio-card-info">
                    <strong>${SecurityUtils.escapeHtml(item.brand)} ${SecurityUtils.escapeHtml(item.model)}</strong>
                    <small>${SecurityUtils.escapeHtml(item.generation_code)} &bull; ${SecurityUtils.escapeHtml(item.year_range)} (${item.car_count} yıl)</small>
                    <div class="studio-card-actions">
                        <button type="button" class="btn btn-secondary btn-xs studio-search-google-btn">🔍 Görsel Ara</button>
                    </div>
                </div>
            `;

            // Tek Tıkla Google Görsellerde Ara + otomatik Ctrl+V hedefi seç
            const searchBtn = card.querySelector(".studio-search-google-btn");
            if (searchBtn) {
                searchBtn.addEventListener("click", (e) => {
                    e.stopPropagation();
                    this.selectedStudioSlug = item.slug_key;
                    const labelEl = document.getElementById("studio-selected-label");
                    if (labelEl) {
                        labelEl.textContent = `Seçili: ${item.brand} ${item.model} (${item.generation_code}) — Beğendiğiniz fotoğrafa Sağ Tık → Resmi Kopyala deyip burada Ctrl + V yapın!`;
                    }
                    this.renderStudioGrid();
                    const genHint = item.generation_code && item.generation_code !== "Standart" ? item.generation_code : "";
                    const q = `${item.year_range.split("–").pop()} ${item.brand} ${item.model} ${genHint} exterior car`.replace(/\s+/g, " ").trim();
                    window.open(`https://www.google.com/search?tbm=isch&q=${encodeURIComponent(q)}`, "_blank", "noopener,noreferrer");
                });
            }

            // Tıklayınca Ctrl+V hedefi olarak seçer
            card.addEventListener("click", () => {
                this.selectedStudioSlug = item.slug_key;
                const labelEl = document.getElementById("studio-selected-label");
                if (labelEl) {
                    labelEl.textContent = `Seçili: ${item.brand} ${item.model} (${item.generation_code}) — Şimdi Ctrl + V ile fotoğraf yapıştırın veya sürükleyip bırakın!`;
                }
                this.renderStudioGrid();
            });

            // Sürükle-Bırak (Drag & Drop) desteği
            card.addEventListener("dragover", (e) => {
                e.preventDefault();
                card.classList.add("is-dragover");
            });
            card.addEventListener("dragleave", () => card.classList.remove("is-dragover"));
            card.addEventListener("drop", async (e) => {
                e.preventDefault();
                card.classList.remove("is-dragover");
                const file = e.dataTransfer?.files?.[0];
                if (file && file.type.startsWith("image/")) {
                    this.selectedStudioSlug = item.slug_key;
                    await this.uploadStudioImageFile(item.slug_key, file);
                }
            });

            grid.appendChild(card);
        });
    },

    async handleStudioPaste(event) {
        const modal = document.getElementById("admin-modal");
        if (!modal || modal.classList.contains("hidden") || this.activeTab !== "studio") return;
        if (!this.selectedStudioSlug || !this.token) return;

        const items = event.clipboardData?.items || [];
        for (const clipItem of items) {
            if (clipItem.type && clipItem.type.startsWith("image/")) {
                event.preventDefault();
                const file = clipItem.getAsFile();
                if (file) {
                    await this.uploadStudioImageFile(this.selectedStudioSlug, file);
                }
                return;
            }
        }
    },

    async uploadStudioImageFile(slugKey, file) {
        const statusEl = document.getElementById("studio-status-text");
        if (statusEl) statusEl.textContent = "Görsel 800×450 WebP olarak sıkıştırılıp kaydediliyor...";
        try {
            const res = await CarAPI.adminUploadStudioPhoto(this.token, slugKey, file);
            const target = this.studioItems.find((i) => i.slug_key === slugKey);
            if (target) {
                target.image_url = res.image_url;
                target.has_real_photo = true;
                target.format = "webp";
            }
            // Sayfadaki tüm eşleşen araç kartlarının görselini anında yeniler
            document.querySelectorAll(`img[src^="/car-image/${slugKey}"]`).forEach((img) => {
                img.src = res.image_url;
            });
            if (statusEl) statusEl.textContent = `✓ ${res.message}`;
            this.renderStudioGrid();
        } catch (err) {
            if (statusEl) statusEl.textContent = err.message;
        }
    },

    /**
     * Yönetici panelini açar; önceden giriş yapılmışsa doğrudan kuyruğu yükler.
     */
    async openModal() {
        document.getElementById("admin-modal").classList.remove("hidden");
        document.body.style.overflow = "hidden";

        if (this.token) {
            await this.loadDashboard();
        } else {
            this.showLoginView();
        }
    },

    /**
     * Modalı kapatır.
     */
    closeModal() {
        document.getElementById("admin-modal").classList.add("hidden");
        document.body.style.overflow = "";
    },

    showLoginView() {
        document.getElementById("admin-login-box").classList.remove("hidden");
        document.getElementById("admin-dashboard-box").classList.add("hidden");
    },

    showDashboardView() {
        document.getElementById("admin-login-box").classList.add("hidden");
        document.getElementById("admin-dashboard-box").classList.remove("hidden");
    },

    async handleLogin() {
        const input = document.getElementById("admin-token-input");
        const errEl = document.getElementById("admin-login-error");
        const token = input.value.trim();

        if (!token) {
            errEl.textContent = "Lütfen yönetici anahtarını girin.";
            return;
        }

        errEl.textContent = "Doğrulanıyor...";
        this.token = token;
        try {
            await this.loadDashboard();
            localStorage.setItem("otokiyas-admin-token", token);
            input.value = "";
            errEl.textContent = "";
        } catch (error) {
            this.token = "";
            errEl.textContent = error.message;
        }
    },

    handleLogout() {
        this.token = "";
        localStorage.removeItem("otokiyas-admin-token");
        this.showLoginView();
    },

    /**
     * Bekleyen araçları ve açık bildirimleri API'den çekip ekrana basar.
     */
    async loadDashboard() {
        const data = await CarAPI.fetchAdminDashboard(this.token);
        this.showDashboardView();

        document.getElementById("adm-stat-approved").textContent = data.stats.approved_cars;
        document.getElementById("adm-stat-pending").textContent = data.stats.pending_cars;
        document.getElementById("adm-stat-reports").textContent = data.stats.open_reports;

        this.renderPendingCars(data.pending_cars || []);
        this.renderOpenReports(data.open_reports || []);
    },

    renderPendingCars(cars) {
        const container = document.getElementById("admin-pending-list");
        container.innerHTML = "";

        if (!cars.length) {
            container.innerHTML = `<p class="muted-hint">Onay bekleyen araç bulunmuyor.</p>`;
            return;
        }

        cars.forEach((car) => {
            const row = document.createElement("div");
            row.className = "admin-item-row";
            row.innerHTML = `
                <div class="admin-item-info">
                    <strong>${SecurityUtils.escapeHtml(car.full_name)}</strong>
                    <small>${car.horsepower} HP &bull; ${car.fuel_consumption} L &bull; ${car.zero_to_hundred} sn &bull; ${CompareManager.formatPrice(car.price)}</small>
                </div>
                <div class="admin-item-actions">
                    <button type="button" class="btn btn-selected btn-xs approve-btn">Onayla</button>
                    <button type="button" class="btn btn-ghost btn-xs reject-btn">Reddet</button>
                </div>
            `;

            row.querySelector(".approve-btn").addEventListener("click", async () => {
                await CarAPI.adminApproveCar(this.token, car.id);
                await this.loadDashboard();
                if (window.CatalogManager) await window.CatalogManager.loadCars(true);
            });

            row.querySelector(".reject-btn").addEventListener("click", async () => {
                await CarAPI.adminRejectCar(this.token, car.id);
                await this.loadDashboard();
            });

            container.appendChild(row);
        });
    },

    renderOpenReports(reports) {
        const container = document.getElementById("admin-reports-list");
        container.innerHTML = "";

        if (!reports.length) {
            container.innerHTML = `<p class="muted-hint">Açık hata veya fiyat bildirimi bulunmuyor.</p>`;
            return;
        }

        reports.forEach((rep) => {
            const priceHint = rep.suggested_price
                ? ` • Önerilen Fiyat: ${CompareManager.formatPrice(rep.suggested_price)}`
                : "";
            const row = document.createElement("div");
            row.className = "admin-item-row";
            row.innerHTML = `
                <div class="admin-item-info">
                    <strong>${SecurityUtils.escapeHtml(rep.car_name)} <span class="sev-badge sev-mid">${SecurityUtils.escapeHtml(rep.report_type.toUpperCase())}</span></strong>
                    <small>${SecurityUtils.escapeHtml(rep.message)}${SecurityUtils.escapeHtml(priceHint)}</small>
                </div>
                <div class="admin-item-actions">
                    ${rep.suggested_price ? '<button type="button" class="btn btn-primary btn-xs apply-price-btn">Fiyatı Uygula</button>' : ""}
                    <button type="button" class="btn btn-selected btn-xs resolve-btn">Çözüldü</button>
                    <button type="button" class="btn btn-ghost btn-xs dismiss-btn">Kapat</button>
                </div>
            `;

            const applyBtn = row.querySelector(".apply-price-btn");
            if (applyBtn) {
                applyBtn.addEventListener("click", async () => {
                    await CarAPI.adminResolveReport(this.token, rep.id, true);
                    await this.loadDashboard();
                    if (window.CatalogManager) await window.CatalogManager.loadCars(true);
                });
            }

            row.querySelector(".resolve-btn").addEventListener("click", async () => {
                await CarAPI.adminResolveReport(this.token, rep.id, false);
                await this.loadDashboard();
            });

            row.querySelector(".dismiss-btn").addEventListener("click", async () => {
                await CarAPI.adminDismissReport(this.token, rep.id);
                await this.loadDashboard();
            });

            container.appendChild(row);
        });
    },
};

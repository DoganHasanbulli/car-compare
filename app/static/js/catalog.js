/**
 * Göz yormayan 3 modlu modern arayüzü yönetir:
 * 1) Keşfet (Yatay Koleksiyon Şeritleri)
 * 2) Markalar (Aşamalı Marka -> Model -> Yıl Akışı)
 * 3) Bana Uygun Arabayı Bul (3 Adımlı Akıllı Sihirbaz)
 * Her model tek kart olarak gösterilir ve kart üzerinden yıl anında değiştirilebilir.
 */
const CatalogManager = {
    activeMode: "discover",
    discoverData: null,
    selectedBrand: "",
    selectedBrandTrim: "",
    wizardState: {
        budget: "10k_18k",
        style: "city",
        priority: "fuel",
    },
    garageIds: [],

    /**
     * Sayfa yüklendiğinde tema, sekmeler, arama, sihirbaz ve verileri başlatır.
     */
    async init() {
        this.initThemeToggle();
        this.bindNavigationEvents();
        this.bindWizardEvents();
        this.bindDetailModalEvents();

        // Kayıtlı Garajım (Favoriler) listesini yükler
        this.loadGarageFromStorage();

        // İlk açılışta Keşfet koleksiyonlarını ve hızlı seçim listesini yükler
        await this.loadCars(true);

        // Paylaşılabilir link (?compare=12,45) ile gelindiyse karşılaştırmayı otomatik açar
        const urlParams = new URLSearchParams(window.location.search);
        const cmpParam = urlParams.get("compare");
        if (cmpParam) {
            const ids = cmpParam.split(",").map((x) => Number(x.trim())).filter((n) => Number.isInteger(n) && n > 0);
            if (ids.length >= 2) {
                CompareManager.openComparisonModal(ids);
            }
        }
    },

    /**
     * Keşfet verilerini ve hızlı karşılaştırma açılır kutularını yükler.
     */
    async loadCars(refreshQuickSelects = false) {
        try {
            const discover = await CarAPI.fetchDiscover();
            this.discoverData = discover;

            this.renderQuickDuels(discover.quick_duels || []);
            this.renderCollections(discover.collections || []);
            this.renderBrandsGrid(discover.brands || []);

            if (refreshQuickSelects) {
                const allData = await CarAPI.fetchCars();
                this.populateQuickSelects(allData.cars || []);
            }

            // Eğer Marka ekranındaysak seçili markanın modellerini de tazele
            if (this.activeMode === "brands" && this.selectedBrand) {
                await this.loadBrandModels(this.selectedBrand);
            }
        } catch (error) {
            document.getElementById("collections-container").innerHTML =
                `<p class="muted-hint">Veriler yüklenemedi: ${error.message}</p>`;
        }
    },

    /**
     * Sekme geçişleri, anlık arama ve marka geri dönüş olaylarını bağlar.
     */
    bindNavigationEvents() {
        // Hero hızlı aksiyon butonları (Sihirbaz & Markalar kısayolu)
        const heroWizBtn = document.getElementById("hero-open-wizard-btn");
        const heroBrandsBtn = document.getElementById("hero-open-brands-btn");
        if (heroWizBtn) {
            heroWizBtn.addEventListener("click", () => {
                this.clearSearchInput();
                this.switchMode("wizard");
                document.getElementById("view-wizard")?.scrollIntoView({ behavior: "smooth", block: "start" });
            });
        }
        if (heroBrandsBtn) {
            heroBrandsBtn.addEventListener("click", () => {
                this.clearSearchInput();
                this.switchMode("brands");
                document.getElementById("view-brands")?.scrollIntoView({ behavior: "smooth", block: "start" });
            });
        }

        // Ana Mod Sekmeleri (Keşfet / Markalar / Sihirbaz / Garajım)
        document.querySelectorAll(".mode-tab").forEach((tab) => {
            tab.addEventListener("click", () => {
                this.clearSearchInput();
                this.switchMode(tab.dataset.mode);
            });
        });

        // Anlık arama kutusu (yazılınca doğrudan gruplu arama sonuçlarını açar)
        const searchInput = document.getElementById("global-search-input");
        const clearBtn = document.getElementById("clear-search-btn");
        let searchTimer = null;

        searchInput.addEventListener("input", () => {
            const q = searchInput.value.trim();
            clearBtn.classList.toggle("hidden", !q);
            clearTimeout(searchTimer);

            if (!q) {
                this.switchMode(this.activeMode);
                return;
            }
            searchTimer = setTimeout(() => this.runGlobalSearch(q), 180);
        });

        clearBtn.addEventListener("click", () => {
            this.clearSearchInput();
            this.switchMode(this.activeMode);
        });

        // Markalar -> Tüm Markalara Geri Dön butonu
        document.getElementById("back-to-brands-btn").addEventListener("click", () => {
            this.selectedBrand = "";
            document.getElementById("brand-models-stage").classList.add("hidden");
            document.getElementById("brands-home").classList.remove("hidden");
        });

        // Seçili marka içinde Normal / Hybrid / GT filtresi
        document.querySelectorAll("#brand-trim-pills .trim-pill").forEach((pill) => {
            pill.addEventListener("click", () => {
                document.querySelectorAll("#brand-trim-pills .trim-pill").forEach((p) => p.classList.remove("is-active"));
                pill.classList.add("is-active");
                this.selectedBrandTrim = pill.dataset.trim || "";
                if (this.selectedBrand) {
                    this.loadBrandModels(this.selectedBrand);
                }
            });
        });
    },

    /**
     * Arama kutusunu temizler.
     */
    clearSearchInput() {
        const searchInput = document.getElementById("global-search-input");
        const clearBtn = document.getElementById("clear-search-btn");
        searchInput.value = "";
        clearBtn.classList.add("hidden");
    },

    /**
     * Aktif görünüm sekmesini değiştirir.
     */
    switchMode(mode) {
        this.activeMode = mode;
        document.querySelectorAll(".mode-tab").forEach((tab) => {
            tab.classList.toggle("is-active", tab.dataset.mode === mode);
        });

        document.getElementById("view-search").classList.add("hidden");
        document.getElementById("view-discover").classList.toggle("hidden", mode !== "discover");
        document.getElementById("view-brands").classList.toggle("hidden", mode !== "brands");
        document.getElementById("view-wizard").classList.toggle("hidden", mode !== "wizard");
        document.getElementById("view-garage").classList.toggle("hidden", mode !== "garage");
        if (mode === "garage") {
            this.renderGarageView();
        }
    },

    /**
     * Garajım (Favoriler) listesini localStorage üzerinden okur ve sayaç rozetini günceller.
     */
    loadGarageFromStorage() {
        try {
            const saved = JSON.parse(localStorage.getItem("otokiyas-garage") || "[]");
            this.garageIds = Array.isArray(saved) ? saved.map(Number).filter(Boolean) : [];
        } catch {
            this.garageIds = [];
        }
        this.updateGarageBadge();
    },

    toggleGarageFavorite(carId) {
        const id = Number(carId);
        if (this.garageIds.includes(id)) {
            this.garageIds = this.garageIds.filter((x) => x !== id);
        } else {
            this.garageIds.push(id);
        }
        localStorage.setItem("otokiyas-garage", JSON.stringify(this.garageIds));
        this.updateGarageBadge();
        this.syncFavoriteButtons();
        if (this.activeMode === "garage") {
            this.renderGarageView();
        }
    },

    isFavorite(carId) {
        return this.garageIds.includes(Number(carId));
    },

    updateGarageBadge() {
        const badge = document.getElementById("garage-count-badge");
        if (badge) badge.textContent = String(this.garageIds.length);
    },

    syncFavoriteButtons() {
        document.querySelectorAll(".car-card").forEach((card) => {
            const id = Number(card.dataset.carId);
            const favBtn = card.querySelector(".fav-heart-btn");
            if (!favBtn) return;
            const fav = this.isFavorite(id);
            favBtn.classList.toggle("is-fav", fav);
            favBtn.textContent = fav ? "♥" : "♡";
        });
    },

    async renderGarageView() {
        const grid = document.getElementById("garage-grid");
        const pill = document.getElementById("garage-total-pill");
        if (!this.garageIds.length) {
            pill.textContent = "0 Araç";
            grid.innerHTML = `<p class="muted-hint">Garajınız henüz boş. Beğendiğiniz araçların üzerindeki ♡ kalp ikonuna tıklayarak buraya kaydedebilirsiniz.</p>`;
            return;
        }
        try {
            const data = await CarAPI.fetchGroupedModels();
            const favModels = (data.models || []).filter((grp) =>
                grp.years.some((v) => this.garageIds.includes(v.id))
            );
            pill.textContent = `${favModels.length} Model`;
            this.renderModelGrid(grid, favModels);
        } catch (err) {
            grid.innerHTML = `<p class="muted-hint">${SecurityUtils.escapeHtml(err.message)}</p>`;
        }
    },

    /**
     * Anlık aramada tüm modelleri gruplu ve temiz şekilde gösterir.
     */
    async runGlobalSearch(query) {
        document.getElementById("view-discover").classList.add("hidden");
        document.getElementById("view-brands").classList.add("hidden");
        document.getElementById("view-wizard").classList.add("hidden");
        document.getElementById("view-search").classList.remove("hidden");

        const grid = document.getElementById("search-results-grid");
        const countEl = document.getElementById("search-results-count");
        document.getElementById("search-results-title").textContent = `"${query}" için Sonuçlar`;

        try {
            const data = await CarAPI.fetchGroupedModels(query);
            countEl.textContent = `${data.count} Model`;
            this.renderModelGrid(grid, data.models || []);
        } catch (err) {
            grid.innerHTML = `<p class="muted-hint">${err.message}</p>`;
        }
    },

    /**
     * Tek tıkla KKTC popüler düello butonlarını oluşturur.
     */
    renderQuickDuels(duels) {
        const container = document.getElementById("quick-duels-list");
        container.innerHTML = "";

        duels.forEach((duel) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "duel-chip";
            btn.textContent = duel.label;
            btn.addEventListener("click", () => CompareManager.openComparisonModal(duel.ids));
            container.appendChild(btn);
        });
    },

    /**
     * SEKME 1: Netflix tarzı yatay kaydırılabilir koleksiyon şeritlerini oluşturur.
     */
    renderCollections(collections) {
        const container = document.getElementById("collections-container");
        container.innerHTML = "";

        collections.forEach((col) => {
            if (!col.items || col.items.length === 0) return;

            const section = document.createElement("div");
            section.className = "collection-shelf";
            section.innerHTML = `
                <div class="shelf-head">
                    <div>
                        <h2 class="shelf-title">${col.title}</h2>
                        <p class="shelf-subtitle">${col.subtitle}</p>
                    </div>
                    <div class="shelf-controls">
                        <button type="button" class="shelf-arrow prev-btn" aria-label="Sola Kaydır">&lsaquo;</button>
                        <button type="button" class="shelf-arrow next-btn" aria-label="Sağa Kaydır">&rsaquo;</button>
                    </div>
                </div>
                <div class="shelf-track"></div>
            `;

            const track = section.querySelector(".shelf-track");
            col.items.forEach((group) => {
                track.appendChild(this.createModelCard(group, true));
            });

            // Yatay kaydırma ok butonları
            section.querySelector(".prev-btn").addEventListener("click", () => {
                track.scrollBy({ left: -340, behavior: "smooth" });
            });
            section.querySelector(".next-btn").addEventListener("click", () => {
                track.scrollBy({ left: 340, behavior: "smooth" });
            });

            container.appendChild(section);
        });
    },

    /**
     * SEKME 2: Aşamalı akış için temiz Marka Kartları ızgarasını oluşturur.
     */
    renderBrandsGrid(brands) {
        const grid = document.getElementById("brands-grid");
        document.getElementById("brands-total-pill").textContent = `${brands.length} Marka`;
        grid.innerHTML = "";

        brands.forEach((b) => {
            const card = document.createElement("button");
            card.type = "button";
            card.className = "brand-stage-card";
            card.innerHTML = `
                <div class="brand-stage-img-wrap">
                    <img src="${b.sample_image}" alt="${b.brand}" loading="lazy">
                    <div class="brand-stage-overlay"></div>
                    <span class="brand-stage-count">${b.model_count} Model</span>
                </div>
                <div class="brand-stage-body">
                    <h3>${b.brand}</h3>
                    <span class="brand-stage-price">${CompareManager.formatPrice(b.min_price)}'den başlayan</span>
                </div>
            `;
            card.addEventListener("click", () => this.openBrandStage(b.brand));
            grid.appendChild(card);
        });
    },

    /**
     * Seçilen markanın model aşamasına geçiş yapar.
     */
    async openBrandStage(brandName) {
        this.selectedBrand = brandName;
        this.selectedBrandTrim = "";

        // Versiyon sekmesini sıfırlar
        document.querySelectorAll("#brand-trim-pills .trim-pill").forEach((p, idx) => {
            p.classList.toggle("is-active", idx === 0);
        });

        document.getElementById("brands-home").classList.add("hidden");
        document.getElementById("brand-models-stage").classList.remove("hidden");
        document.getElementById("selected-brand-title").textContent = brandName;

        await this.loadBrandModels(brandName);
    },

    /**
     * Sadece seçili markanın gruplanmış modellerini getirir.
     */
    async loadBrandModels(brandName) {
        const grid = document.getElementById("brand-models-grid");
        const countEl = document.getElementById("selected-brand-count");
        grid.innerHTML = `<p class="muted-hint">Modeller yükleniyor...</p>`;

        try {
            const data = await CarAPI.fetchGroupedModels("", brandName, this.selectedBrandTrim);
            countEl.textContent = `${data.count} Model`;
            this.renderModelGrid(grid, data.models || []);
        } catch (err) {
            grid.innerHTML = `<p class="muted-hint">${err.message}</p>`;
        }
    },

    /**
     * SEKME 3: 'Bana Uygun Arabayı Bul' sihirbazı olaylarını bağlar.
     */
    bindWizardEvents() {
        document.querySelectorAll(".wizard-options").forEach((groupEl) => {
            const groupName = groupEl.dataset.group;
            groupEl.querySelectorAll(".wiz-opt").forEach((btn) => {
                btn.addEventListener("click", () => {
                    groupEl.querySelectorAll(".wiz-opt").forEach((b) => b.classList.remove("is-active"));
                    btn.classList.add("is-active");
                    this.wizardState[groupName] = btn.dataset.val;
                });
            });
        });

        document.getElementById("run-wizard-btn").addEventListener("click", async () => {
            const btn = document.getElementById("run-wizard-btn");
            const wrap = document.getElementById("wizard-results-wrap");
            const grid = document.getElementById("wizard-results-grid");

            btn.disabled = true;
            btn.textContent = "En Uygun Arabalar Hesaplanıyor...";

            try {
                const data = await CarAPI.fetchRecommendations(
                    this.wizardState.budget,
                    this.wizardState.style,
                    this.wizardState.priority
                );
                wrap.classList.remove("hidden");
                this.renderModelGrid(grid, data.models || [], true);
                wrap.scrollIntoView({ behavior: "smooth", block: "start" });
            } catch (err) {
                alert(err.message);
            } finally {
                btn.disabled = false;
                btn.textContent = "✦ Bana Uygun 6 Arabayı Göster";
            }
        });
    },

    /**
     * Verilen ızgara konteynerine gruplu model kartlarını işler.
     */
    renderModelGrid(container, models, showMatchBadge = false) {
        container.innerHTML = "";
        if (!models.length) {
            container.innerHTML = `<p class="muted-hint">Kriterlere uygun model bulunamadı.</p>`;
            return;
        }
        models.forEach((group) => {
            container.appendChild(this.createModelCard(group, false, showMatchBadge));
        });
    },

    /**
     * Versiyon tipine göre rozet CSS sınıfını döndürür.
     */
    getTrimClass(trimType) {
        if (trimType === "Hybrid") return "trim-hybrid";
        if (trimType === "GT / Sport") return "trim-gt";
        return "trim-normal";
    },

    /**
     * Göz yormayan, sade ve kart içi YIL SEÇİCİLİ model kartı oluşturur.
     * Yıl değiştirildiğinde fotoğraf, fiyat ve teknik şerit anında güncellenir.
     */
    createModelCard(group, isShelfCard = false, showMatchBadge = false) {
        let activeCar = group.default_car;
        const isSelected = CompareManager.isSelected(activeCar.id);

        const card = document.createElement("article");
        card.className = `car-card clean-model-card ${isShelfCard ? "shelf-card" : ""} ${isSelected ? "is-selected" : ""}`;
        card.dataset.carId = activeCar.id;

        const yearOptionsHtml = group.years
            .map(
                (v) => `<option value="${v.id}" ${v.id === activeCar.id ? "selected" : ""}>${v.year}</option>`
            )
            .join("");

        const matchBannerHtml = showMatchBadge && group.match_reason
            ? `<div class="match-reason-strip"><span>%${group.match_percent} Uyum</span><small>${group.match_reason}</small></div>`
            : "";

        card.innerHTML = `
            <div class="car-image-wrap">
                <img src="${activeCar.image_url}" alt="${activeCar.full_name}" class="car-image" loading="lazy" decoding="async">
                <div class="car-image-overlay"></div>
                <span class="trim-badge ${this.getTrimClass(activeCar.trim_type)}">${SecurityUtils.escapeHtml(activeCar.trim_type)}</span>
                <button type="button" class="fav-heart-btn ${this.isFavorite(activeCar.id) ? "is-fav" : ""}" aria-label="Garajıma Ekle" title="Garajıma Ekle">
                    ${this.isFavorite(activeCar.id) ? "♥" : "♡"}
                </button>
            </div>
            ${matchBannerHtml}
            <div class="car-body clean-car-body">
                <div class="car-title-row">
                    <div>
                        <div class="car-brand">${activeCar.brand}</div>
                        <h3 class="car-model">${activeCar.model}</h3>
                    </div>
                    <select class="card-year-select" aria-label="Üretim Yılı Seç">
                        ${yearOptionsHtml}
                    </select>
                </div>

                <div class="clean-price-row">
                    <span class="car-price">${CompareManager.formatPrice(activeCar.price)}</span>
                    <span class="clean-spec-line">${activeCar.horsepower} HP &middot; ${activeCar.fuel_consumption} L &middot; ${activeCar.zero_to_hundred} sn</span>
                </div>

                <div class="card-actions">
                    <button type="button" class="btn btn-secondary detail-btn">Detay</button>
                    <button type="button" class="btn ${isSelected ? "btn-selected" : "btn-secondary"} compare-toggle-btn">
                        ${isSelected ? "Seçildi ✓" : "+ Karşılaştır"}
                    </button>
                </div>
            </div>
        `;

        const imgEl = card.querySelector(".car-image");
        const priceEl = card.querySelector(".car-price");
        const specLineEl = card.querySelector(".clean-spec-line");
        const yearSelect = card.querySelector(".card-year-select");
        const compareBtn = card.querySelector(".compare-toggle-btn");

        // 0 ms Yıl Geçişi: Bu modelin tüm benzersiz kasa fotoğraflarını arka planda ön belleğe alır
        const uniqueUrls = [...new Set(group.years.map((v) => v.image_url))];
        uniqueUrls.forEach((url) => {
            if (url !== activeCar.image_url) {
                const preload = new Image();
                preload.decoding = "async";
                preload.src = url;
            }
        });

        // Kart içi yıl değiştiğinde fotoğrafı, fiyatı ve teknik özetini 0 ms gecikmeyle günceller
        yearSelect.addEventListener("change", () => {
            const chosenId = Number(yearSelect.value);
            const found = group.years.find((v) => v.id === chosenId);
            if (!found) return;

            activeCar = found;
            card.dataset.carId = activeCar.id;
            imgEl.src = activeCar.image_url;
            imgEl.alt = activeCar.full_name;
            priceEl.textContent = CompareManager.formatPrice(activeCar.price);
            specLineEl.textContent = `${activeCar.horsepower} HP · ${activeCar.fuel_consumption} L · ${activeCar.zero_to_hundred} sn`;

            const nowSelected = CompareManager.isSelected(activeCar.id);
            card.classList.toggle("is-selected", nowSelected);
            compareBtn.className = `btn ${nowSelected ? "btn-selected" : "btn-secondary"} compare-toggle-btn`;
            compareBtn.textContent = nowSelected ? "Seçildi ✓" : "+ Karşılaştır";
        });

        // Kalp (Garajım) butonuna tıklanınca favoriye ekler/çıkarır
        const favBtn = card.querySelector(".fav-heart-btn");
        if (favBtn) {
            favBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                this.toggleGarageFavorite(activeCar.id);
            });
        }

        // Fotoğrafa veya Detay butonuna tıklanınca o an seçili yılın detayını açar
        card.querySelector(".car-image-wrap").addEventListener("click", () => this.openDetailModal(activeCar));
        card.querySelector(".detail-btn").addEventListener("click", () => this.openDetailModal(activeCar));

        // Karşılaştır butonu o an seçili yılı sepete ekler/çıkarır
        compareBtn.addEventListener("click", () => {
            CompareManager.toggleCar(activeCar);
            this.syncSelectionStates();
        });

        return card;
    },

    /**
     * İsimle hızlı karşılaştırma açılır kutularını doldurur.
     */
    populateQuickSelects(cars) {
        const select1 = document.getElementById("quick-car-1");
        const select2 = document.getElementById("quick-car-2");
        select1.length = 1;
        select2.length = 1;

        cars.forEach((car) => {
            select1.add(new Option(car.full_name, car.id));
            select2.add(new Option(car.full_name, car.id));
        });
    },

    /**
     * Detay modalı kapatma olaylarını bağlar.
     */
    bindDetailModalEvents() {
        document.getElementById("close-detail-btn").addEventListener("click", () => this.closeDetailModal());
        document.getElementById("detail-modal-overlay").addEventListener("click", () => this.closeDetailModal());
    },

    /**
     * Tek bir aracın tüm verilerini, kronik sorunlarını ve fotoğraf değiştirme aracını açar.
     */
    async openDetailModal(car) {
        const modal = document.getElementById("detail-modal");
        const titleEl = document.getElementById("detail-modal-title");
        const subtitleEl = document.getElementById("detail-modal-subtitle");
        const bodyEl = document.getElementById("detail-modal-body");

        titleEl.textContent = car.full_name;
        subtitleEl.textContent = "KKTC Katalog Referanslarına Göre Bağımsız Araç Performans Kartı";
        bodyEl.innerHTML = `<p class="muted-hint">Araç performans kartı hazırlanıyor...</p>`;
        modal.classList.remove("hidden");
        document.body.style.overflow = "hidden";

        // Karşılaştırma olmadan da bar yüzdelerini ve skoru backend profil servisinden çeker
        let statBars = {
            horsepower: 60,
            top_speed: 60,
            zero_to_hundred: 60,
            fuel_consumption: 60,
            price: 60,
            overall: 60,
        };
        let characterLabel = "Dengeli Seçenek";
        let activeCar = car;

        try {
            const profile = await CarAPI.fetchSingleCarProfile(car.id);
            if (profile && profile.stat_bars) {
                statBars = profile.stat_bars;
                characterLabel = profile.character_label || characterLabel;
                if (profile.car) activeCar = profile.car;
            }
        } catch (err) {
            // Hata durumunda mevcut araç verisiyle devam eder
        }

        const isSelected = CompareManager.isSelected(activeCar.id);
        const themeClass = activeCar.trim_type === "GT / Sport"
            ? "theme-rose"
            : (activeCar.trim_type === "Hybrid" ? "theme-emerald" : "theme-blue");

        const cardHtml = CompareManager.buildStandaloneCarCardHtml(activeCar, statBars, {
            themeClass,
            highlights: null,
            isOverallWinner: false,
            winCount: null,
            characterLabel,
            showPhotoSwapBtn: true,
            cardDelayIndex: 0,
        });

        bodyEl.innerHTML = `
            ${cardHtml}
            <div id="detail-report-box" class="detail-photo-picker hidden" style="margin-top:8px;">
                <span class="section-mini-label" style="margin-bottom:4px;">Hata veya KKTC Fiyat Güncellemesi Bildir</span>
                <div class="form-grid-3">
                    <select id="report-type-in" class="input-field">
                        <option value="fiyat">KKTC Fiyatı Eski</option>
                        <option value="teknik">Teknik Veri Hatası</option>
                        <option value="fotograf">Yanlış Fotoğraf</option>
                        <option value="kronik">Eksik Kronik Sorun</option>
                    </select>
                    <input type="number" id="report-price-in" class="input-field" placeholder="Önerilen Fiyat (£ opsiyonel)">
                    <input type="text" id="report-msg-in" class="input-field" placeholder="Kısa açıklama yazın...">
                </div>
                <div class="form-footer-actions">
                    <span id="report-status-msg" class="ai-status-msg" style="margin-right:auto;"></span>
                    <button id="send-report-btn" class="btn btn-primary btn-xs" type="button">Bildirimi Gönder</button>
                </div>
            </div>
            <div class="detail-bottom-actions">
                <button id="toggle-report-box-btn" type="button" class="btn btn-ghost btn-sm">Hata / Fiyat Bildir</button>
                <button id="detail-compare-toggle-btn" type="button" class="btn ${isSelected ? "btn-selected" : "btn-primary"}">
                    ${isSelected ? "✓ Karşılaştırma Sepetinde" : "+ Karşılaştırmaya Ekle"}
                </button>
            </div>
        `;

        // Tekli araç kartındaki tüm barları canlı sayaç ve ışık animasyonuyla doldurur
        CompareManager.animateBarsInContainer(bodyEl);

        // Detay kartından doğrudan karşılaştırmaya ekleme/çıkarma butonu
        const cmpToggleBtn = document.getElementById("detail-compare-toggle-btn");
        cmpToggleBtn.addEventListener("click", () => {
            CompareManager.toggleCar(activeCar);
            this.syncSelectionStates();
            const nowSelected = CompareManager.isSelected(activeCar.id);
            cmpToggleBtn.className = `btn ${nowSelected ? "btn-selected" : "btn-primary"}`;
            cmpToggleBtn.textContent = nowSelected ? "✓ Karşılaştırma Sepetinde" : "+ Karşılaştırmaya Ekle";
        });

        // Hata / Fiyat Bildir paneli olaylarını bağlar
        const toggleReportBtn = document.getElementById("toggle-report-box-btn");
        const reportBox = document.getElementById("detail-report-box");
        const sendReportBtn = document.getElementById("send-report-btn");

        if (toggleReportBtn && reportBox) {
            toggleReportBtn.addEventListener("click", () => {
                reportBox.classList.toggle("hidden");
            });
        }
        if (sendReportBtn) {
            sendReportBtn.addEventListener("click", async () => {
                const rType = document.getElementById("report-type-in").value;
                const rPriceRaw = document.getElementById("report-price-in").value.trim();
                const rMsg = document.getElementById("report-msg-in").value.trim();
                const statusEl = document.getElementById("report-status-msg");

                sendReportBtn.disabled = true;
                statusEl.textContent = "Gönderiliyor...";
                try {
                    const res = await CarAPI.reportCar(
                        activeCar.id,
                        rType,
                        rMsg,
                        rPriceRaw ? Number(rPriceRaw) : null
                    );
                    statusEl.textContent = res.message;
                    document.getElementById("report-msg-in").value = "";
                    document.getElementById("report-price-in").value = "";
                } catch (err) {
                    statusEl.textContent = err.message;
                } finally {
                    sendReportBtn.disabled = false;
                }
            });
        }

        // Fotoğraf Değiştir paneli olaylarını bağlar
        const pickerBtn = document.getElementById("toggle-photo-picker-btn");
        const pickerBox = document.getElementById("detail-photo-picker");
        const customBtn = document.getElementById("detail-save-custom-url");

        const applyNewPhoto = async (newUrl) => {
            const statusEl = document.getElementById("detail-picker-status");
            statusEl.textContent = "Fotoğraf indiriliyor ve kaydediliyor...";
            try {
                const res = await CarAPI.setCarImage(activeCar.id, newUrl);
                activeCar.image_url = res.image_url;
                car.image_url = res.image_url;
                const heroImg = bodyEl.querySelector(".detail-hero-img-target");
                if (heroImg) heroImg.src = res.image_url;
                document.querySelectorAll(`.car-card[data-car-id="${activeCar.id}"] .car-image`).forEach((el) => {
                    el.src = res.image_url;
                });
                statusEl.textContent = "Fotoğraf başarıyla güncellendi!";
            } catch (err) {
                statusEl.textContent = err.message;
            }
        };

        if (pickerBtn && pickerBox) {
            pickerBtn.addEventListener("click", async () => {
                pickerBox.classList.toggle("hidden");
                if (pickerBox.classList.contains("hidden")) return;

                const gridEl = document.getElementById("detail-candidates-grid");
                const statusEl = document.getElementById("detail-picker-status");
                gridEl.innerHTML = "";
                statusEl.textContent = "Bu yıl ve kasa için doğrulanmış fotoğraflar aranıyor...";

                try {
                    const data = await CarAPI.fetchImageCandidates(activeCar.id);
                    if (!data.candidates || data.candidates.length === 0) {
                        statusEl.textContent = "Alternatif bulunamadı; aşağıya özel fotoğraf URL'si yapıştırabilirsiniz.";
                        return;
                    }
                    statusEl.textContent = "Kullanmak istediğiniz fotoğrafa tıklayın:";
                    data.candidates.forEach((cand) => {
                        const cardBtn = document.createElement("button");
                        cardBtn.type = "button";
                        cardBtn.className = "photo-cand-card";
                        cardBtn.innerHTML = `
                            <img src="${cand.url}" alt="${cand.title}" loading="lazy">
                            <span class="photo-cand-score">Puan: ${cand.score}</span>
                        `;
                        cardBtn.addEventListener("click", () => applyNewPhoto(cand.url));
                        gridEl.appendChild(cardBtn);
                    });
                } catch (err) {
                    statusEl.textContent = err.message;
                }
            });
        }

        if (customBtn) {
            customBtn.addEventListener("click", () => {
                const url = document.getElementById("detail-custom-url").value.trim();
                if (url) applyNewPhoto(url);
            });
        }

        // Cihazdan doğrudan dosya yükleme (JPG/PNG/WebP -> 800x450 WebP)
        const pickerEl = document.getElementById("detail-photo-picker");
        if (pickerEl) {
            const uploadRow = document.createElement("div");
            uploadRow.className = "custom-url-row";
            uploadRow.innerHTML = `
                <input type="file" id="detail-file-upload" accept="image/jpeg,image/png,image/webp" class="input-field">
                <button id="detail-upload-btn" class="btn btn-secondary btn-xs" type="button">Dosya Yükle</button>
            `;
            pickerEl.appendChild(uploadRow);

            uploadRow.querySelector("#detail-upload-btn").addEventListener("click", async () => {
                const fileInput = uploadRow.querySelector("#detail-file-upload");
                const statusEl = document.getElementById("detail-picker-status");
                if (!fileInput.files || !fileInput.files[0]) {
                    statusEl.textContent = "Lütfen önce bir görsel dosyası seçin.";
                    return;
                }
                statusEl.textContent = "Fotoğraf WebP olarak sıkıştırılıp yükleniyor...";
                try {
                    const res = await CarAPI.uploadCarImage(activeCar.id, fileInput.files[0]);
                    activeCar.image_url = res.image_url;
                    car.image_url = res.image_url;
                    const heroImg = bodyEl.querySelector(".detail-hero-img-target");
                    if (heroImg) heroImg.src = res.image_url;
                    document.querySelectorAll(`.car-card[data-car-id="${activeCar.id}"] .car-image`).forEach((el) => {
                        el.src = res.image_url;
                    });
                    statusEl.textContent = res.message;
                } catch (err) {
                    statusEl.textContent = err.message;
                }
            });
        }
    },

    /**
     * Araç detay modalını kapatır ve sayfa kaydırmasını geri açar.
     */
    closeDetailModal() {
        document.getElementById("detail-modal").classList.add("hidden");
        document.body.style.overflow = "";
    },

    /**
     * Açık / Koyu tema tercihini localStorage üzerinde saklayarak yönetir.
     */
    initThemeToggle() {
        const savedTheme = localStorage.getItem("otokiyas-theme") || "light";
        this.applyTheme(savedTheme);

        const toggleBtn = document.getElementById("theme-toggle-btn");
        if (toggleBtn) {
            toggleBtn.addEventListener("click", () => {
                const current = document.documentElement.getAttribute("data-theme") || "light";
                const next = current === "light" ? "dark" : "light";
                this.applyTheme(next);
                localStorage.setItem("otokiyas-theme", next);
            });
        }
    },

    /**
     * Seçilen temayı HTML kök öğesine uygular.
     */
    applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        const iconEl = document.getElementById("theme-icon");
        if (iconEl) {
            iconEl.textContent = theme === "dark" ? "☀" : "☾";
        }
    },

    /**
     * Sepetteki değişikliklere göre ekrandaki tüm kartların seçili görünümünü günceller.
     */
    syncSelectionStates() {
        document.querySelectorAll(".car-card").forEach((card) => {
            const carId = Number(card.dataset.carId);
            const selected = CompareManager.isSelected(carId);
            const btn = card.querySelector(".compare-toggle-btn");
            if (!btn) return;

            card.classList.toggle("is-selected", selected);
            btn.className = `btn ${selected ? "btn-selected" : "btn-secondary"} compare-toggle-btn`;
            btn.textContent = selected ? "Seçildi ✓" : "+ Karşılaştır";
        });
    },
};

// Sayfa tamamen yüklendiğinde tüm yöneticileri başlatır
document.addEventListener("DOMContentLoaded", () => {
    window.CatalogManager = CatalogManager;
    CompareManager.init();
    AddCarManager.init();
    AdminManager.init();
    CatalogManager.init();
});

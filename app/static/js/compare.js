/**
 * Karşılaştırma sepetini, hızlı karşılaştırmayı, her araç için bağımsız performans
 * kartlarını (hem karşılaştırmada hem tekli görünümde) ve gelişmiş bar animasyonlarını yönetir.
 */
const CompareManager = {
    selectedCars: [],
    maxLimit: 4,

    // 4 araç için rafine renk temaları
    themeClasses: ["theme-blue", "theme-rose", "theme-emerald", "theme-amber"],

    // Kart içinde barlarla gösterilecek teknik ve bütçe metrikleri
    metrics: [
        { key: "horsepower", label: "Motor Gücü", format: (v) => `${v} HP` },
        { key: "top_speed", label: "Maksimum Hız", format: (v) => `${v} km/s` },
        { key: "zero_to_hundred", label: "0-100 km/s Hızlanma", format: (v) => `${v} sn` },
        { key: "fuel_consumption", label: "Yakıt Ekonomisi", format: (v) => `${v} L/100km` },
        { key: "price", label: "KKTC Bütçe Avantajı", format: (v) => CompareManager.formatPrice(v) },
    ],

    /**
     * Olay dinleyicilerini (event listeners) bağlar.
     */
    init() {
        document.getElementById("clear-compare-btn").addEventListener("click", () => this.clearAll());
        document.getElementById("open-compare-btn").addEventListener("click", () => {
            const ids = this.selectedCars.map((c) => c.id);
            this.openComparisonModal(ids);
        });

        // Karşılaştırma modalı kapatma olayları
        document.getElementById("close-modal-btn").addEventListener("click", () => this.closeModal());
        document.getElementById("modal-overlay").addEventListener("click", () => this.closeModal());
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                this.closeModal();
                if (window.CatalogManager) {
                    window.CatalogManager.closeDetailModal();
                }
            }
        });

        // İsimle hızlı karşılaştırma butonu
        document.getElementById("quick-compare-btn").addEventListener("click", () => {
            const id1 = Number(document.getElementById("quick-car-1").value);
            const id2 = Number(document.getElementById("quick-car-2").value);

            if (!id1 || !id2) {
                alert("Lütfen hızlı karşılaştırma için 2 farklı araç seçin.");
                return;
            }
            if (id1 === id2) {
                alert("Lütfen birbirinden farklı iki araç seçin.");
                return;
            }
            this.openComparisonModal([id1, id2]);
        });
    },

    /**
     * Bir aracı karşılaştırma listesine ekler veya zaten varsa çıkarır.
     */
    toggleCar(car) {
        const existsIndex = this.selectedCars.findIndex((c) => c.id === car.id);

        if (existsIndex > -1) {
            this.selectedCars.splice(existsIndex, 1);
        } else {
            if (this.selectedCars.length >= this.maxLimit) {
                alert(`En fazla ${this.maxLimit} aracı aynı anda karşılaştırabilirsiniz.`);
                return false;
            }
            this.selectedCars.push(car);
        }

        this.renderCompareBar();
        return true;
    },

    /**
     * Verilen araç ID'sinin seçili olup olmadığını kontrol eder.
     */
    isSelected(carId) {
        return this.selectedCars.some((c) => c.id === carId);
    },

    /**
     * Tüm seçimleri temizler ve katalog kartlarını günceller.
     */
    clearAll() {
        this.selectedCars = [];
        this.renderCompareBar();
        if (window.CatalogManager) {
            window.CatalogManager.syncSelectionStates();
        }
    },

    /**
     * Ekranın altındaki sabit karşılaştırma çubuğunu mini fotoğraflarla günceller.
     */
    renderCompareBar() {
        const bar = document.getElementById("compare-bar");
        const listEl = document.getElementById("selected-cars-list");
        const countEl = document.getElementById("selected-count");
        const openBtn = document.getElementById("open-compare-btn");

        if (this.selectedCars.length === 0) {
            bar.classList.add("hidden");
            return;
        }

        bar.classList.remove("hidden");
        countEl.textContent = this.selectedCars.length;
        openBtn.disabled = this.selectedCars.length < 2;

        listEl.innerHTML = "";
        this.selectedCars.forEach((car) => {
            const chip = document.createElement("span");
            chip.className = "selected-chip";
            chip.innerHTML = `
                <img src="${car.image_url}" alt="${car.full_name}" class="chip-thumb">
                <span>${car.brand} ${car.model} (${car.year})</span>
                <button type="button" aria-label="Kaldır">&times;</button>
            `;

            chip.querySelector("button").addEventListener("click", () => {
                this.toggleCar(car);
                if (window.CatalogManager) {
                    window.CatalogManager.syncSelectionStates();
                }
            });
            listEl.appendChild(chip);
        });
    },

    /**
     * KKTC piyasa standardı olan İngiliz Sterlini (£) formatlayıcı.
     */
    formatPrice(amount) {
        return "£" + new Intl.NumberFormat("en-GB").format(amount);
    },

    /**
     * Versiyon tipine göre rozet sınıfı döndürür.
     */
    getTrimClass(trimType) {
        if (trimType === "Hybrid") return "trim-hybrid";
        if (trimType === "GT / Sport") return "trim-gt";
        return "trim-normal";
    },

    /**
     * Verilen konteyner içindeki tüm gelişmiş güç barlarını 0%'dan hedef genişliğe
     * akıcı şekilde doldurur ve yanındaki yüzde sayılarını canlı sayaçla (count-up) artırır.
     */
    animateBarsInContainer(container) {
        if (!container) return;

        requestAnimationFrame(() => {
            setTimeout(() => {
                container.querySelectorAll(".v13-bar-row").forEach((row) => {
                    const fillEl = row.querySelector(".v13-bar-fill");
                    const pctEl = row.querySelector(".v13-pct-counter");
                    if (!fillEl) return;

                    const target = Number(fillEl.dataset.targetWidth || 0);
                    const delayMs = Number(fillEl.dataset.delayMs || 0);

                    // Barın yay efektli dolma animasyonunu başlatır
                    fillEl.style.transitionDelay = `${delayMs}ms`;
                    fillEl.style.width = `${target}%`;

                    // Yüzde metnini 0'dan hedef değere akıcı sayaç animasyonuyla yükseltir
                    if (pctEl) {
                        setTimeout(() => {
                            const duration = 850;
                            const startTime = performance.now();
                            const step = (now) => {
                                const progress = Math.min(1, (now - startTime) / duration);
                                // Ease-out kübik eğri
                                const eased = 1 - Math.pow(1 - progress, 3);
                                pctEl.textContent = `%${Math.round(eased * target)}`;
                                if (progress < 1) {
                                    requestAnimationFrame(step);
                                }
                            };
                            requestAnimationFrame(step);
                        }, delayMs);
                    }
                });
            }, 55);
        });
    },

    /**
     * Hem karşılaştırmada hem de tek araca bakıldığında kullanılan
     * bağımsız, eksiksiz Araç Performans Kartı HTML'ini üretir.
     */
    buildStandaloneCarCardHtml(car, statBars, options = {}) {
        const {
            themeClass = "theme-blue",
            highlights = null,
            isOverallWinner = false,
            winCount = null,
            characterLabel = "",
            showPhotoSwapBtn = false,
            cardDelayIndex = 0,
        } = options;

        const score = statBars?.overall ?? 0;

        // Kartın kendi 5 animasyonlu güç barı
        const barsHtml = this.metrics
            .map((metric, idx) => {
                const pct = statBars?.[metric.key] ?? 20;
                const isWinner = highlights ? highlights[metric.key] === car[metric.key] : pct >= 82;
                const delayMs = 70 + cardDelayIndex * 90 + idx * 115;

                return `
                    <div class="v13-bar-row ${isWinner ? "is-winner" : ""}">
                        <div class="v13-bar-top">
                            <span class="v13-bar-label">${metric.label}</span>
                            <span class="v13-bar-val-group">
                                ${highlights && isWinner ? '<span class="v13-win-pill">★ EN İYİ</span>' : ""}
                                <strong class="v13-bar-val">${metric.format(car[metric.key])}</strong>
                                <span class="v13-pct-counter">%0</span>
                            </span>
                        </div>
                        <div class="v13-bar-track">
                            <div
                                class="v13-bar-fill"
                                data-target-width="${pct}"
                                data-delay-ms="${delayMs}"
                            >
                                <span class="v13-bar-ticks"></span>
                                <span class="v13-bar-gloss"></span>
                                <span class="v13-bar-shimmer"></span>
                                <span class="v13-bar-spark"></span>
                            </div>
                        </div>
                    </div>
                `;
            })
            .join("");

        // Kartın kendi kronik sorunlar listesi
        const issuesHtml =
            !car.chronic_issues || car.chronic_issues.length === 0
                ? `<p class="v13-issue-empty">Bilinen önemli bir kronik sorun kaydı yok.</p>`
                : car.chronic_issues
                      .map(
                          (issue) => `
                            <div class="issue-item">
                                <strong>${issue.title}</strong>
                                <span class="sev-badge sev-${issue.severity_code}">${issue.severity}</span>
                                <p>${issue.description}</p>
                            </div>
                        `
                      )
                      .join("");

        const subBadgeHtml = winCount !== null
            ? `<span class="v13-meta-pill">${winCount}/5 Kategoride En İyi</span>`
            : (characterLabel ? `<span class="v13-meta-pill">${characterLabel}</span>` : "");

        const photoSwapHtml = showPhotoSwapBtn
            ? `<button id="toggle-photo-picker-btn" class="btn btn-secondary btn-xs photo-swap-btn" type="button">Fotoğrafı Değiştir</button>`
            : "";

        return `
            <article class="v13-car-card ${themeClass} ${isOverallWinner ? "is-overall-winner" : ""}">
                <div class="v13-card-stripe"></div>

                <div class="v13-card-hero">
                    <img
                        src="${car.image_url}"
                        alt="${car.full_name}"
                        class="v13-card-img ${showPhotoSwapBtn ? "detail-hero-img-target" : ""}"
                    >
                    <div class="v13-card-hero-grad"></div>
                    <span class="trim-badge ${this.getTrimClass(car.trim_type)}">${car.trim_type}</span>
                    ${isOverallWinner ? '<span class="v13-leader-badge">★ Genel Lider</span>' : ""}
                    <span class="v13-score-badge">Skor <strong>${score}</strong>/100</span>
                    ${photoSwapHtml}
                </div>

                <div class="v13-card-head">
                    <div>
                        <div class="v13-card-brand">${car.brand} &bull; ${car.year} ${car.is_verified ? '<span class="verified-chip" title="Doğrulanmış fabrika ve piyasa verisi">✓ Doğrulanmış</span>' : ""}</div>
                        <h3 class="v13-card-model">${car.model}</h3>
                    </div>
                    <div class="v13-card-price-box">
                        <span class="v13-card-price">${this.formatPrice(car.price)}</span>
                        ${subBadgeHtml}
                    </div>
                </div>

                <!-- Fotoğraf değiştirici yalnızca tekli detay kartında aktif olur -->
                ${showPhotoSwapBtn ? `
                <div id="detail-photo-picker" class="detail-photo-picker hidden" style="margin: 0 18px 14px;">
                    <p class="muted-hint" id="detail-picker-status">Bu yıl ve kasa için doğrulanmış alternatif fotoğraflar yükleniyor...</p>
                    <div id="detail-candidates-grid" class="photo-candidates-grid"></div>
                    <div class="custom-url-row">
                        <input type="url" id="detail-custom-url" class="input-field" placeholder="Veya özel fotoğraf URL'si yapıştır (https://...)">
                        <button id="detail-save-custom-url" class="btn btn-primary btn-xs" type="button">Uygula</button>
                    </div>
                </div>` : ""}

                <div class="v13-card-bars">
                    ${barsHtml}
                </div>

                <div class="v13-card-issues">
                    <div class="v13-issues-title">Bilinen Kronik Sorunlar</div>
                    ${issuesHtml}
                </div>
            </article>
        `;
    },

    /**
     * API'den karşılaştırma verisini çeker, modalı açar ve tüm kart barlarını animasyonla doldurur.
     */
    async openComparisonModal(carIds) {
        try {
            const data = await CarAPI.fetchComparison(carIds);
            const arena = document.getElementById("compare-arena");
            this.renderComparisonArena(data);
            document.getElementById("compare-modal").classList.remove("hidden");
            document.body.style.overflow = "hidden";

            // Paylaşılabilir karşılaştırma linkini tarayıcı adres çubuğuna yansıtır
            const shareUrl = `${window.location.origin}${window.location.pathname}?compare=${carIds.join(",")}`;
            window.history.replaceState({}, "", shareUrl);

            this.bindShareEvents(data.cars || [], shareUrl);
            this.animateBarsInContainer(arena);
        } catch (error) {
            alert(error.message);
        }
    },

    /**
     * Karşılaştırma modalını kapatır ve sayfa kaydırmasını geri açar.
     */
    closeModal() {
        document.getElementById("compare-modal").classList.add("hidden");
        document.body.style.overflow = "";
        if (window.location.search.includes("compare=")) {
            window.history.replaceState({}, "", window.location.pathname);
        }
    },

    /**
     * Paylaşım butonlarını (Linki Kopyala ve WhatsApp'ta Paylaş) canlı bağlar.
     */
    bindShareEvents(cars, shareUrl) {
        const copyBtn = document.getElementById("copy-compare-link-btn");
        const waBtn = document.getElementById("wa-compare-share-btn");

        if (copyBtn) {
            copyBtn.addEventListener("click", async () => {
                try {
                    await navigator.clipboard.writeText(shareUrl);
                    copyBtn.textContent = "✓ Link Kopyalandı!";
                    setTimeout(() => { copyBtn.textContent = "🔗 Linki Kopyala"; }, 2200);
                } catch {
                    prompt("Karşılaştırma linkini kopyalayın:", shareUrl);
                }
            });
        }

        if (waBtn) {
            const names = cars.map((c) => c.full_name).join(" vs ");
            const waText = encodeURIComponent(`OtoKıyas KKTC Karşılaştırması: ${names} -> ${shareUrl}`);
            waBtn.href = `https://wa.me/?text=${waText}`;
        }
    },

    /**
     * Karşılaştırma modalında her araba için kendi bağımsız performans kartını (yan yana 2 sütun)
     * ve hemen altında Genel Sonuç & Değerlendirme özetini oluşturur.
     */
    renderComparisonArena(data) {
        const arena = document.getElementById("compare-arena");
        const { cars, highlights, stat_bars: statBars, winner_counts: winnerCounts, summary } = data;

        const cardsHtml = cars
            .map((car, index) => {
                const cid = String(car.id);
                const themeClass = this.themeClasses[index % this.themeClasses.length];
                const isOverallWinner = Boolean(summary && summary.overall_winner_id === car.id);

                return this.buildStandaloneCarCardHtml(car, statBars[cid], {
                    themeClass,
                    highlights,
                    isOverallWinner,
                    winCount: winnerCounts[cid] ?? 0,
                    showPhotoSwapBtn: false,
                    cardDelayIndex: index,
                });
            })
            .join("");

        const summaryHtml = summary && summary.overall_winner_name
            ? `
                <section class="cmp-section cmp-verdict-section">
                    <div class="cmp-section-title">
                        <span class="section-step">SONUÇ</span>
                        <h3>Genel Sonuç ve Değerlendirme</h3>
                    </div>
                    <div class="verdict-card">
                        <div class="verdict-main">
                            <div class="verdict-badge">GENEL KAZANAN</div>
                            <h4 class="verdict-winner-name">${summary.overall_winner_name}</h4>
                            <p class="verdict-text">${summary.verdict_text}</p>
                        </div>
                        <div class="verdict-score-box">
                            <span class="verdict-score-num">${summary.overall_winner_score}</span>
                            <span class="verdict-score-sub">/ 100 Puan</span>
                            <span class="verdict-wins-pill">${summary.overall_winner_wins}/${summary.total_metrics} Kategoride Lider</span>
                        </div>
                    </div>
                    <div class="verdict-highlights-grid">
                        <div class="verdict-mini-card">
                            <span class="verdict-mini-label">Performans Lideri</span>
                            <strong>${summary.performance_leader.name}</strong>
                            <small>${summary.performance_leader.detail}</small>
                        </div>
                        <div class="verdict-mini-card">
                            <span class="verdict-mini-label">Ekonomi &amp; Bütçe Lideri</span>
                            <strong>${summary.economy_leader.name}</strong>
                            <small>${summary.economy_leader.detail}</small>
                        </div>
                    </div>
                </section>
            `
            : "";

        const shareAndCalcHtml = `
            <div class="share-compare-bar">
                <span class="muted-hint">Bu karşılaştırmayı arkadaşlarınla paylaş:</span>
                <div class="share-compare-btns">
                    <button id="copy-compare-link-btn" class="btn btn-secondary btn-xs" type="button">🔗 Linki Kopyala</button>
                    <a id="wa-compare-share-btn" class="btn btn-selected btn-xs" href="#" target="_blank" rel="noopener noreferrer">WhatsApp'ta Paylaş</a>
                </div>
            </div>

        `;

        arena.innerHTML = `
            <div class="v13-compare-grid">
                ${cardsHtml}
            </div>
            ${summaryHtml}
            ${shareAndCalcHtml}
        `;
    },
};

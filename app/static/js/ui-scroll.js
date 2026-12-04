/**
 * Sayfa kaydırma (scroll) deneyimini yöneten izole UI modülü:
 * - Navbar altındaki akıcı okuma/kaydırma ilerleme çubuğu
 * - Dairesel ilerleme halkalı yüzen 'Yukarı Çık' butonu
 * - Alt karşılaştırma çubuğu açıkken butonun çakışmasını önleyen akıllı konumlandırma
 */
const ScrollUI = {
    ringCircumference: 2 * Math.PI * 19, // r=19 için çevre (~119.38)

    /**
     * Sayfa kaydırma dinleyicilerini ve başlangıç stillerini hazırlar.
     */
    init() {
        this.progressBar = document.getElementById("scroll-progress-bar");
        this.topBtn = document.getElementById("scroll-top-btn");
        this.ringFill = document.getElementById("scroll-ring-fill");

        if (!this.topBtn || !this.progressBar) return;

        // Dairesel ilerleme halkasının başlangıç çizgi uzunluğunu ayarlar
        if (this.ringFill) {
            this.ringFill.style.strokeDasharray = `${this.ringCircumference}`;
            this.ringFill.style.strokeDashoffset = `${this.ringCircumference}`;
        }

        // Performans için requestAnimationFrame ile optimize edilmiş scroll dinleyicisi
        let ticking = false;
        window.addEventListener("scroll", () => {
            if (!ticking) {
                requestAnimationFrame(() => {
                    this.updateScrollIndicators();
                    ticking = false;
                });
                ticking = true;
            }
        }, { passive: true });

        // Yukarı Çık butonuna tıklandığında sayfanın en üstüne yumuşakça kaydırır
        this.topBtn.addEventListener("click", () => {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });

        this.updateScrollIndicators();
    },

    /**
     * Mevcut kaydırma konumuna göre üst çubuğu, dairesel halkayı ve buton görünürlüğünü günceller.
     */
    updateScrollIndicators() {
        const scrollTop = window.scrollY || document.documentElement.scrollTop;
        const docHeight = document.documentElement.scrollHeight - window.innerHeight;
        const ratio = docHeight > 0 ? Math.min(1, Math.max(0, scrollTop / docHeight)) : 0;

        // 1. Üst ilerleme çubuğunu günceller
        this.progressBar.style.width = `${(ratio * 100).toFixed(2)}%`;

        // 2. Dairesel ilerleme halkasını günceller
        if (this.ringFill) {
            const offset = this.ringCircumference * (1 - ratio);
            this.ringFill.style.strokeDashoffset = `${offset}`;
        }

        // 3. 300px aşağı inildiğinde Yukarı Çık butonunu gösterir
        this.topBtn.classList.toggle("is-visible", scrollTop > 300);

        // 4. Alt karşılaştırma çubuğu görünürse Yukarı Çık butonunu biraz yukarı kaldırır
        const compareBar = document.getElementById("compare-bar");
        const hasCompareBar = compareBar && !compareBar.classList.contains("hidden");
        this.topBtn.classList.toggle("above-compare-bar", Boolean(hasCompareBar));
    },
};

// Sayfa yüklendiğinde kaydırma arayüzünü başlatır
document.addEventListener("DOMContentLoaded", () => {
    ScrollUI.init();
});

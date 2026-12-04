/**
 * XSS (Cross-Site Scripting) saldırılarını önlemek için tüm dinamik metinleri
 * ve URL'leri güvenli hale getiren izole ön yüz güvenlik modülü.
 */
const SecurityUtils = {
    /**
     * HTML özel karakterlerini kaçırarak (escape) kötü amaçlı script enjeksiyonunu engeller.
     */
    escapeHtml(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    },

    /**
     * Yalnızca güvenli görsel yollarına (/car-image/..., https://..., http://...) izin verir.
     */
    safeUrl(url) {
        const s = String(url ?? "").trim();
        if (s.startsWith("/") || s.startsWith("https://") || s.startsWith("http://")) {
            return this.escapeHtml(s);
        }
        return "/car-image/suzuki-swift-normal-2022";
    },
};

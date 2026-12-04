/**
 * Backend JSON API uç noktalarıyla iletişim kuran izole API katmanı.
 * Diğer JS dosyaları doğrudan URL bilmez, sadece bu fonksiyonları çağırır.
 */
const CarAPI = {
    /**
     * Aktif AI sağlayıcısını (Groq / Gemini) ve hız sınırı durumunu getirir.
     */
    async fetchSystemStatus() {
        const response = await fetch("/api/system/status");
        if (!response.ok) return { ai_provider: "none", ai_ready: false };
        return await response.json();
    },

    /**
     * Tüm onaylı araç kayıtlarını getirir.
     */
    async fetchCars(searchQuery = "", brand = "", year = "", trim = "") {
        const params = new URLSearchParams();
        if (searchQuery) params.append("q", searchQuery);
        if (brand) params.append("brand", brand);
        if (year) params.append("year", year);
        if (trim) params.append("trim", trim);

        const response = await fetch(`/api/cars?${params.toString()}`);
        if (!response.ok) throw new Error("Araç listesi yüklenirken bir hata oluştu.");
        return await response.json();
    },

    /**
     * Keşfet koleksiyonlarını, marka kartlarını ve hazır KKTC düellolarını getirir.
     */
    async fetchDiscover() {
        const response = await fetch("/api/discover");
        if (!response.ok) throw new Error("Keşfet verileri yüklenemedi.");
        return await response.json();
    },

    /**
     * Model bazlı gruplanmış araç kartlarını getirir.
     */
    async fetchGroupedModels(searchQuery = "", brand = "", trim = "", maxPrice = "") {
        const params = new URLSearchParams();
        if (searchQuery) params.append("q", searchQuery);
        if (brand) params.append("brand", brand);
        if (trim) params.append("trim", trim);
        if (maxPrice) params.append("max_price", maxPrice);

        const response = await fetch(`/api/models?${params.toString()}`);
        if (!response.ok) throw new Error("Modeller yüklenemedi.");
        return await response.json();
    },

    /**
     * 3 adımlı 'Bana Uygun Arabayı Bul' sihirbazı önerilerini getirir.
     */
    async fetchRecommendations(budget, style, priority) {
        const response = await fetch("/api/recommend", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ budget, style, priority }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Öneriler hesaplanamadı.");
        return data;
    },

    /**
     * Seçilen araç ID'leri için karşılaştırma verisini getirir.
     */
    async fetchComparison(carIds) {
        const response = await fetch(`/api/compare?ids=${carIds.join(",")}`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Karşılaştırma verisi alınamadı.");
        return data;
    },

    /**
     * Tek bir aracın bağımsız performans kartı profilini getirir.
     */
    async fetchSingleCarProfile(carId) {
        const response = await fetch(`/api/cars/${carId}/profile`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Araç profili alınamadı.");
        return data;
    },

    /**
     * Sıfır Manuel Girişli AI Otomatik Ekleme: sadece Marka, Model ve Yıl gönderir.
     */
    async aiQuickAddCar(brand, model, year, adminToken = "") {
        const headers = { "Content-Type": "application/json" };
        if (adminToken) headers["X-Admin-Token"] = adminToken;

        const response = await fetch("/api/cars/ai-quick-add", {
            method: "POST",
            headers,
            body: JSON.stringify({ brand, model, year }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Otomatik ekleme başarısız oldu.");
        return data;
    },

    /**
     * Önizleme için AI teknik verilerini ve doğrulanmış fotoğraf adaylarını getirir.
     */
    async aiAutofillCar(brand, model, year) {
        const response = await fetch("/api/cars/ai-autofill", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ brand, model, year }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "AI otomatik doldurma sırasında hata oluştu.");
        return data;
    },

    /**
     * Manuel/Önizlemeli yeni araç kaydını gönderir.
     */
    async createCar(payload, adminToken = "") {
        const headers = { "Content-Type": "application/json" };
        if (adminToken) headers["X-Admin-Token"] = adminToken;

        const response = await fetch("/api/cars", {
            method: "POST",
            headers,
            body: JSON.stringify(payload),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Araç kaydedilemedi.");
        return data;
    },

    /**
     * Bir araç için hata veya KKTC fiyat güncelleme bildirimi gönderir.
     */
    async reportCar(carId, reportType, message, suggestedPrice = null) {
        const response = await fetch(`/api/cars/${carId}/report`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                report_type: reportType,
                message,
                suggested_price: suggestedPrice,
            }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Bildirim gönderilemedi.");
        return data;
    },

    /**
     * Mevcut bir araç için doğrulanmış alternatif fotoğrafları getirir.
     */
    async fetchImageCandidates(carId) {
        const response = await fetch(`/api/cars/${carId}/image-candidates`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Fotoğraf adayları getirilemedi.");
        return data;
    },

    /**
     * Mevcut bir aracın fotoğrafını yeni seçilen URL ile günceller.
     */
    /**
     * Cihazdan doğrudan seçilen fotoğraf dosyasını (JPG/PNG/WebP) sunucuya yükler.
     */
    async uploadCarImage(carId, file) {
        const formData = new FormData();
        formData.append("image", file);
        const response = await fetch(`/api/cars/${carId}/upload-image`, {
            method: "POST",
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Fotoğraf yüklenemedi.");
        return data;
    },

    async setCarImage(carId, imageUrl) {
        const response = await fetch(`/api/cars/${carId}/set-image`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image_url: imageUrl }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Fotoğraf güncellenemedi.");
        return data;
    },

    /**
     * Yönetici (Admin) Paneli API çağrıları.
     */
    async fetchAdminDashboard(token) {
        const response = await fetch("/api/admin/dashboard", {
            headers: { "X-Admin-Token": token },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Yönetici paneline erişilemedi.");
        return data;
    },

    async adminApproveCar(token, carId) {
        const response = await fetch(`/api/admin/cars/${carId}/approve`, {
            method: "POST",
            headers: { "X-Admin-Token": token },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Onaylama başarısız.");
        return data;
    },

    async adminRejectCar(token, carId) {
        const response = await fetch(`/api/admin/cars/${carId}/reject`, {
            method: "POST",
            headers: { "X-Admin-Token": token },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Reddetme başarısız.");
        return data;
    },

    async adminResolveReport(token, reportId, applyPrice = false) {
        const response = await fetch(`/api/admin/reports/${reportId}/resolve`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Admin-Token": token,
            },
            body: JSON.stringify({ apply_suggested_price: applyPrice }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Bildirim çözülemedi.");
        return data;
    },

    /**
     * Admin Kasa Fotoğraf Stüdyosu listesini getirir.
     */
    async fetchAdminPhotoStudio(token) {
        const response = await fetch("/api/admin/photo-studio", {
            headers: { "X-Admin-Token": token },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Fotoğraf stüdyosu yüklenemedi.");
        return data;
    },

    /**
     * Admin Stüdyoda Ctrl+V veya sürükle-bırak ile kasa fotoğrafı yükler.
     */
    async adminUploadStudioPhoto(token, slugKey, file) {
        const formData = new FormData();
        formData.append("image", file, file.name || "pasted-car.png");
        const response = await fetch(`/api/admin/photo-studio/${encodeURIComponent(slugKey)}/upload`, {
            method: "POST",
            headers: { "X-Admin-Token": token },
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Kasa fotoğrafı yüklenemedi.");
        return data;
    },

    async adminDismissReport(token, reportId) {
        const response = await fetch(`/api/admin/reports/${reportId}/dismiss`, {
            method: "POST",
            headers: { "X-Admin-Token": token },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Bildirim kapatılamadı.");
        return data;
    },
};

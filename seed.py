import sys
from app import create_app, db
from app.models.car import Car, ChronicIssue, CarReport
from app.services.image_service import get_generation_code, build_generation_slug_key
from app.services.chronic_issues_data import get_real_chronic_issues


def _expand_years(
    start_year: int,
    end_year: int,
    base_hp: int,
    base_speed: int,
    base_zero_100: float,
    base_fuel: float,
    start_price: int,
    end_price: int,
) -> list[tuple]:
    """
    Verilen başlangıç ve bitiş yılları arasındaki her yıl için gerçekçi fiyat artışı
    ve hafif nesil iyileştirmeleriyle yıllık kayıt listesi üretir.
    """
    years_count = max(1, end_year - start_year)
    rows = []
    for y in range(start_year, end_year + 1):
        ratio = (y - start_year) / years_count
        # Yıla göre fiyatı 100 GBP'lik basamaklara yuvarlayarak gerçekçi piyasa eğrisi üretir
        price = int(round((start_price + (end_price - start_price) * ratio) / 100.0) * 100)
        hp = int(round(base_hp + ratio * max(0, round(base_hp * 0.04))))
        speed = int(round(base_speed + ratio * 3))
        zero_100 = round(max(3.5, base_zero_100 - ratio * 0.2), 1)
        fuel = round(max(3.2, base_fuel - ratio * 0.2), 1)
        rows.append((y, hp, speed, zero_100, fuel, price))
    return rows


# 12 Marka, 72 Benzersiz Model/Versiyon (Normal, Hybrid, GT / Sport) ve Geniş Yıl Aralıkları
KKTC_CATALOG_SPECS = [
    # ======================== SUZUKI (Normal, Hybrid, Sport/GT) ========================
    ("suzuki-swift-normal", "Suzuki", "Swift 1.2 Benzinli", "Normal", 2013, 2022, 90, 175, 12.1, 4.9, 5800, 10800, [
        ("Kabin Trim Sesleri", "Sert plastik aksamlardan bozuk yollarda hafif tıkırtı gelebilir.", "Düşük"),
        ("Direksiyon Kutusu Boşluğu", "Yüksek kilometrelerde ön takım burçları kontrol ister.", "Orta"),
    ]),
    ("suzuki-swift-hybrid", "Suzuki", "Swift 1.2 Hybrid", "Hybrid", 2018, 2025, 83, 175, 12.2, 4.3, 9400, 14800, [
        ("12V Mild-Hybrid Akü", "Uzun süre kullanılmadığında Start-Stop aküsü zayıflayabilir.", "Düşük"),
        ("Sert Süspansiyon", "Şehir içi çukurlarda arka amortisörler sert hissedilebilir.", "Düşük"),
    ]),
    ("suzuki-swift-sport", "Suzuki", "Swift Sport 1.4 Boosterjet (GT)", "GT / Sport", 2018, 2024, 140, 210, 8.1, 5.6, 12500, 18900, [
        ("Sert Spor Süspansiyon", "Bozuk zeminlerde Monroe spor amortisörler konforu azaltır.", "Düşük"),
        ("Ön Fren ve Lastik Aşınması", "Hafif ve atik yapısı nedeniyle performanslı sürüşte lastikler hızlı aşınır.", "Düşük"),
    ]),
    ("suzuki-vitara-normal", "Suzuki", "Vitara 1.6 Benzinli", "Normal", 2015, 2020, 120, 180, 11.5, 5.7, 10200, 14500, [
        ("Bagaj Kapağı Kilit Ayarı", "Bagaj kapağı tam kapanması için bazen sert kapatma ister.", "Düşük"),
        ("Yol ve Rüzgar Sesi", "Yüksek hızlarda kabin içi yalıtım rakiplerinden zayıf kalabilir.", "Düşük"),
    ]),
    ("suzuki-vitara-turbo", "Suzuki", "Vitara S 1.4 Boosterjet (GT)", "GT / Sport", 2017, 2024, 140, 200, 9.5, 5.5, 12800, 21200, [
        ("Turbo Hortum Kelepçeleri", "Yüksek kilometrede turbo basınç hortumları kontrol edilmelidir.", "Orta"),
        ("Multimedya Ekran Tepkisi", "Eski serilerde dokunmatik ekran tepkisi yavaştır.", "Düşük"),
    ]),
    ("suzuki-ignis-normal", "Suzuki", "Ignis 1.2 Benzinli", "Normal", 2016, 2020, 90, 170, 11.8, 4.8, 7800, 10600, [
        ("Arka Süspansiyon Zıplaması", "Kısa aks mesafesi nedeniyle kasislerde sert tepki verir.", "Düşük"),
    ]),
    ("suzuki-ignis-hybrid", "Suzuki", "Ignis 1.2 Hybrid", "Hybrid", 2020, 2025, 83, 165, 12.4, 4.4, 10800, 14900, [
        ("Dar Arka Koltuk", "Arka koltuk 2 yetişkin için daha uygundur.", "Düşük"),
    ]),
    ("suzuki-baleno", "Suzuki", "Baleno 1.2 Dualjet", "Normal", 2016, 2021, 90, 180, 12.1, 4.6, 7500, 10800, [
        ("Arka Amortisör Sertliği", "Yüklü kullanımda arka süspansiyon çalışma mesafesi kısadır.", "Düşük"),
    ]),
    ("suzuki-jimny", "Suzuki", "Jimny 1.5 AllGrip 4x4", "Normal", 2019, 2025, 102, 145, 12.6, 6.8, 18200, 25800, [
        ("Direksiyon Titremesi", "Arazi kullanımı sonrası rot-balans ve panhard burçları kontrol ister.", "Orta"),
        ("Yüksek Hızda Rüzgar Sesi", "Kutu tasarımı nedeniyle 110 km/s üstünde ses artar.", "Düşük"),
    ]),

    # ======================== MAZDA (Normal, Sport, Roadster) ========================
    ("mazda-demio-normal", "Mazda", "Demio (Mazda 2) 1.3", "Normal", 2013, 2021, 92, 175, 11.2, 5.2, 6200, 11200, [
        ("Katlanır Ayna Motoru", "Sıcak iklim ve yıkama sonrası elektrikli ayna dişlileri takılabilir.", "Düşük"),
        ("Arka Diz Mesafesi", "Sınıfına göre arka koltuk yaşam alanı dardır.", "Düşük"),
    ]),
    ("mazda-demio-sport", "Mazda", "Demio 1.5 Skyactiv Sport", "GT / Sport", 2016, 2024, 115, 188, 9.1, 5.0, 8800, 15400, [
        ("İnce Boya Hassasiyeti", "Taş izlerine karşı kaput boyası hassastır.", "Düşük"),
        ("Katlanır Ayna Dişlisi", "Elektrikli aynalarda zamanla mekanizma sesi olabilir.", "Düşük"),
    ]),
    ("mazda-3-normal", "Mazda", "Mazda 3 (Axela) 1.5", "Normal", 2014, 2022, 111, 185, 10.4, 5.5, 8200, 16800, [
        ("Multimedya Hayalet Dokunuş", "2014-2018 kasalarda sıcak havada ekranda kendi kendine tıklama görülebilir.", "Orta"),
    ]),
    ("mazda-3-turbo", "Mazda", "Mazda 3 2.0 Skyactiv-G Sport", "GT / Sport", 2018, 2025, 165, 210, 8.2, 6.1, 13800, 23500, [
        ("Arka Görüş Açısı", "Geniş C sütunu nedeniyle geri manevrada kamera desteği önemlidir.", "Düşük"),
        ("Sert Spor Süspansiyon", "18 inç jantlı versiyonlarda kasisler belirgin hissedilir.", "Düşük"),
    ]),
    ("mazda-cx3", "Mazda", "CX-3 1.5 Skyactiv", "Normal", 2016, 2024, 111, 183, 10.2, 5.7, 11500, 20500, [
        ("Klima Evaporatör Sızıntısı", "Sıcak iklimde klima soğutma performans kaybı yaşanabilir.", "Orta"),
        ("Sınırlı Bagaj Hacmi", "Kompakt crossover yapısından dolayı bagaj hacmi küçüktür.", "Düşük"),
    ]),
    ("mazda-cx5", "Mazda", "CX-5 2.0 Skyactiv", "Normal", 2015, 2024, 165, 192, 9.8, 6.8, 12800, 26500, [
        ("Ön Fren Diski Aşınması", "Ağır gövde nedeniyle şehir içi kullanımda diskler erken yorulabilir.", "Orta"),
        ("Katlanır Ayna Mekanizması", "Nem ve toz kaynaklı ayna takılması görülebilir.", "Düşük"),
    ]),
    ("mazda-6", "Mazda", "Mazda 6 (Atenza) 2.0", "Normal", 2015, 2023, 165, 214, 8.9, 6.3, 11200, 21800, [
        ("i-ELOOP Kapasitör Uyarısı", "Akü zayıfladığında enerji geri kazanım sistemi uyarı verebilir.", "Orta"),
    ]),
    ("mazda-mx5", "Mazda", "MX-5 Miata 2.0 Roadster (GT)", "GT / Sport", 2016, 2024, 184, 219, 6.5, 6.6, 16500, 28500, [
        ("Kabin Yalıtımı", "Tente tavan yapısı nedeniyle otoyol hızlarında rüzgar sesi belirgindir.", "Düşük"),
        ("Şanzıman Dişli Hassasiyeti", "2016 erken üretim manuel serilerde agresif kullanımda kontrol önerilir.", "Orta"),
    ]),

    # ======================== TOYOTA (Normal, Hybrid, GR Sport) ========================
    ("toyota-vitz-normal", "Toyota", "Vitz 1.3 Benzinli", "Normal", 2013, 2021, 95, 175, 11.5, 5.2, 5900, 10600, [
        ("CVT Yağ Bakımı", "Şanzıman yağı zamanında değişmezse düşük hızlarda uğultu yapabilir.", "Düşük"),
    ]),
    ("toyota-vitz-rs", "Toyota", "Vitz RS / GR Sport 1.5", "GT / Sport", 2015, 2020, 109, 185, 9.8, 5.5, 8600, 12800, [
        ("Alçak Spor Tampon", "Yüksek kasislerde ön ek sürtme riski taşır.", "Düşük"),
    ]),
    ("toyota-passo", "Toyota", "Passo 1.0", "Normal", 2014, 2022, 69, 155, 14.2, 4.8, 5600, 9900, [
        ("3 Silindir Motor Titreşimi", "Rölantide ve klima açıkken hafif titreşim iletebilir.", "Düşük"),
    ]),
    ("toyota-aqua-hybrid", "Toyota", "Aqua 1.5 Hybrid", "Hybrid", 2014, 2024, 100, 170, 10.4, 3.6, 7400, 15200, [
        ("Hibrit Batarya Filtresi", "Arka koltuk altındaki soğutma filtresi tozlanırsa batarya ısınabilir.", "Orta"),
    ]),
    ("toyota-yaris-hybrid", "Toyota", "Yaris 1.5 Hybrid", "Hybrid", 2017, 2025, 116, 175, 9.7, 3.8, 10200, 19800, [
        ("12V Akü Zayıflaması", "Araç uzun süre kullanılmadığında 12V yardımcı akü boşalabilir.", "Düşük"),
    ]),
    ("toyota-gr-yaris", "Toyota", "GR Yaris 1.6 Turbo 4WD", "GT / Sport", 2020, 2025, 261, 230, 5.5, 8.2, 29500, 41500, [
        ("Sert Pist Süspansiyonu", "Günlük bozuk şehir yollarında oldukça sert bir sürüş sunar.", "Düşük"),
        ("Yüksek Bakım & Lastik Maliyeti", "Performans fren ve lastik parçaları standart modellerden pahalıdır.", "Orta"),
    ]),
    ("toyota-corolla-normal", "Toyota", "Corolla 1.6 Benzinli", "Normal", 2014, 2021, 132, 195, 10.2, 6.3, 9200, 15200, [
        ("Atmosferik Tork Yapısı", "Yokuşlarda yüksek devir çevirme ihtiyacı duyar.", "Düşük"),
    ]),
    ("toyota-corolla-hybrid", "Toyota", "Corolla 1.8 Hybrid", "Hybrid", 2018, 2025, 122, 180, 10.5, 4.3, 13200, 22800, [
        ("12V Akü Boşalması", "Seyrek kullanımda küçük 12V akü erken zayıflayabilir.", "Düşük"),
    ]),
    ("toyota-chr-hybrid", "Toyota", "C-HR 1.8 Hybrid", "Hybrid", 2017, 2025, 122, 170, 10.8, 4.7, 14200, 26500, [
        ("Arka Görüş Açısı", "Tasarım nedeniyle arka camlar küçük ve C sütunu geniştir.", "Düşük"),
        ("EGR Kurumlanması", "Yüksek kilometrelerde EGR valfi temizliği gerekebilir.", "Orta"),
    ]),
    ("toyota-rav4-hybrid", "Toyota", "RAV4 2.5 Hybrid", "Hybrid", 2017, 2025, 218, 180, 8.1, 5.3, 18500, 33800, [
        ("Yüksek Voltaj Kablo Soketi", "AWD modellerde arka kablo soketi nem kontrolü ister.", "Orta"),
    ]),
    ("toyota-hilux", "Toyota", "Hilux 2.4 D-4D 4x4", "Normal", 2016, 2025, 150, 170, 12.8, 8.0, 17800, 32500, [
        ("DPF Rejenerasyon Uyarısı", "Sürekli şehir içi kısa mesafede partikül filtresi dolabilir.", "Orta"),
    ]),
    ("toyota-gt86", "Toyota", "GT86 / GR86 2.0 Coupe", "GT / Sport", 2014, 2024, 200, 226, 7.4, 7.8, 13500, 29500, [
        ("Boxer Motor Buji Bakımı", "Motor yerleşimi nedeniyle buji değişimi standart araçlardan uzun sürer.", "Orta"),
    ]),

    # ======================== HONDA (Normal, Hybrid, RS / Type R) ========================
    ("honda-fit-normal", "Honda", "Fit (Jazz) 1.3 Benzinli", "Normal", 2014, 2021, 100, 180, 11.2, 5.1, 6800, 11200, [
        ("CVT Şanzıman Yağı", "40-50 bin km'de bir orijinal Honda HCF-2 yağı ile bakım ister.", "Düşük"),
    ]),
    ("honda-fit-hybrid", "Honda", "Fit 1.5 e:HEV Hybrid", "Hybrid", 2016, 2025, 109, 175, 9.4, 3.8, 8800, 15600, [
        ("i-DCD Çift Kavrama (2016-2019)", "Eski nesil hibritlerde şanzıman yazılım ve kavrama kontrolü önemlidir.", "Orta"),
    ]),
    ("honda-fit-rs", "Honda", "Fit RS 1.5 Sport", "GT / Sport", 2015, 2023, 132, 195, 8.9, 5.6, 9400, 15200, [
        ("Sert Süspansiyon", "RS spor yayları bozuk asfaltta sert hissedilir.", "Düşük"),
    ]),
    ("honda-vezel-normal", "Honda", "Vezel (HR-V) 1.5 Benzinli", "Normal", 2015, 2021, 131, 185, 10.4, 6.0, 11200, 16500, [
        ("Yol Sesi Yalıtımı", "Otoyol hızlarında lastik sesi kabine yansıyabilir.", "Düşük"),
    ]),
    ("honda-vezel-hybrid", "Honda", "Vezel 1.5 e:HEV Hybrid", "Hybrid", 2016, 2025, 131, 175, 9.8, 4.8, 12800, 25800, [
        ("Direksiyon Dişli Sesi", "Bazı serilerde dururken direksiyon çevirince hafif tıkırtı görülebilir.", "Orta"),
    ]),
    ("honda-civic-normal", "Honda", "Civic 1.5 VTEC Turbo", "Normal", 2016, 2024, 182, 200, 8.1, 6.6, 12500, 24500, [
        ("Klima Kondansatör Sızıntısı", "10. nesil (2016-2021) serilerde klima gazı kaçırma sorunu bilinmektedir.", "Orta"),
    ]),
    ("honda-civic-typer", "Honda", "Civic Type R 2.0 Turbo", "GT / Sport", 2017, 2025, 320, 272, 5.7, 8.5, 26500, 46500, [
        ("2. Vites Senkromeç Hassasiyeti", "Yüksek devirli agresif vites geçişlerinde şanzıman yağı bakımı kritiktir.", "Orta"),
        ("Yüksek Lastik & Fren Maliyeti", "Brembo fren ve 20 inç performans lastikleri maliyetlidir.", "Orta"),
    ]),
    ("honda-crv-hybrid", "Honda", "CR-V 2.0 e:HEV Hybrid", "Hybrid", 2019, 2025, 184, 180, 8.8, 5.5, 20500, 32500, [
        ("Yüksek Hız Motor Sesi", "Uzun yokuşlarda benzinli jeneratör yüksek devirde duyulabilir.", "Düşük"),
    ]),

    # ======================== NISSAN (Normal, e-Power, Nismo) ========================
    ("nissan-note-normal", "Nissan", "Note 1.2 Benzinli", "Normal", 2014, 2020, 80, 170, 12.2, 5.1, 6200, 9400, [
        ("Jatco CVT Bakımı", "Şanzıman yağı aksatılırsa düşük hızlarda sarsıntı yapabilir.", "Orta"),
    ]),
    ("nissan-note-epower", "Nissan", "Note e-Power Hybrid", "Hybrid", 2017, 2025, 116, 170, 8.9, 3.9, 8600, 14800, [
        ("Jeneratör Motor Sesi", "Batarya dolarken 3 silindirli motor devri anlık yükselebilir.", "Düşük"),
    ]),
    ("nissan-note-nismo", "Nissan", "Note Nismo S (GT)", "GT / Sport", 2016, 2022, 140, 195, 8.4, 5.8, 9800, 15200, [
        ("Sert Nismo Süspansiyon", "Spor şasi ve sert yaylar şehir içi konforunu azaltır.", "Düşük"),
    ]),
    ("nissan-march", "Nissan", "March (Micra) 1.2", "Normal", 2013, 2021, 80, 170, 13.5, 5.3, 5200, 10200, [
        ("CVT Hassasiyeti", "Düzenli yağ değişimi yapılmazsa kalkışta titreme yapabilir.", "Orta"),
    ]),
    ("nissan-juke-normal", "Nissan", "Juke 1.0 / 1.2 DIG-T", "Normal", 2015, 2024, 114, 180, 11.0, 5.9, 8400, 17500, [
        ("DCT Düşük Hız Tereddüdü", "Dur-kalk trafikte ilk kalkışta hafif gecikme olabilir.", "Orta"),
    ]),
    ("nissan-juke-nismo", "Nissan", "Juke Nismo RS 1.6 Turbo", "GT / Sport", 2015, 2019, 218, 220, 7.0, 7.4, 11500, 15800, [
        ("Yüksek Yakıt Tüketimi", "Performanslı kullanımda şehir içi tüketim hızla yükselir.", "Düşük"),
    ]),
    ("nissan-qashqai", "Nissan", "Qashqai 1.3 DIG-T", "Normal", 2016, 2025, 158, 199, 9.2, 6.4, 10800, 24500, [
        ("Termostat Gövdesi Sızıntısı", "1.3 benzinli motorlarda plastik termostat yuvası kontrol edilmelidir.", "Orta"),
    ]),

    # ======================== VOLKSWAGEN (Normal, GTI, R) ========================
    ("vw-polo-normal", "Volkswagen", "Polo 1.0 TSI", "Normal", 2015, 2025, 95, 187, 10.8, 5.2, 8200, 17800, [
        ("DSG Kavrama Aşınması", "Kuru tip 7 ileri DSG yoğun trafikte titreme yapabilir.", "Orta"),
    ]),
    ("vw-polo-gti", "Volkswagen", "Polo GTI 2.0 TSI", "GT / Sport", 2018, 2025, 200, 237, 6.7, 6.4, 15800, 25500, [
        ("Su Pompası / Termostat", "EA888 2.0 TSI motorlarda devirdaim gövdesi sızıntı kontrolü ister.", "Orta"),
    ]),
    ("vw-golf-normal", "Volkswagen", "Golf 1.5 TSI / eTSI", "Normal", 2015, 2025, 150, 224, 8.5, 5.5, 10500, 23500, [
        ("DSG Kavrama Titremesi", "Yoğun şehir içi trafikte düşük vites geçişlerinde titreme görülebilir.", "Orta"),
    ]),
    ("vw-golf-gti", "Volkswagen", "Golf GTI 2.0 TSI", "GT / Sport", 2015, 2025, 245, 250, 6.2, 7.2, 15500, 33500, [
        ("Termostat / Su Pompası", "2.0 TSI serisinde soğutma sıvısı seviyesi düzenli takip edilmelidir.", "Orta"),
    ]),
    ("vw-golf-r", "Volkswagen", "Golf R 2.0 TSI 4Motion", "GT / Sport", 2016, 2025, 320, 250, 4.7, 8.1, 19500, 41500, [
        ("Haldex 4Motion Bakımı", "Dört çeker sisteminin yağ ve pompa filtresi düzenli temizlenmelidir.", "Orta"),
    ]),
    ("vw-tiguan", "Volkswagen", "Tiguan 1.5 TSI", "Normal", 2017, 2025, 150, 202, 9.2, 6.6, 15800, 31500, [
        ("Sunroof Tahliye Kanalları", "Panoramik tavanlı araçlarda tahliye kanalları düzenli temizlenmelidir.", "Orta"),
    ]),

    # ======================== BMW (Normal & M Performance) ========================
    ("bmw-118i", "BMW", "118i M Sport", "Normal", 2015, 2024, 136, 213, 8.7, 6.0, 11500, 25800, [
        ("Motor Takozu Aşınması", "3 silindirli motor yapısından dolayı üst motor takozu erken yorulabilir.", "Orta"),
    ]),
    ("bmw-m135i", "BMW", "M135i xDrive (GT)", "GT / Sport", 2019, 2025, 306, 250, 4.8, 7.6, 24500, 38500, [
        ("Yüksek Fren & Lastik Maliyeti", "M Sport fren sistemi ve performans lastikleri maliyetlidir.", "Orta"),
    ]),
    ("bmw-320i", "BMW", "320i M Sport", "Normal", 2015, 2025, 184, 235, 7.1, 6.8, 14800, 36500, [
        ("Soğutma Sistemi Hortumları", "Yüksek kilometrelerde plastik flanş ve hortumlarda sızıntı riski vardır.", "Yüksek"),
    ]),
    ("bmw-m340i", "BMW", "M340i xDrive (GT)", "GT / Sport", 2019, 2025, 374, 250, 4.4, 8.2, 33500, 52000, [
        ("Yüksek İşletme Maliyeti", "3.0 6 silindirli B58 motor güvenilirdir ancak bakım ve sigorta gideri yüksektir.", "Orta"),
    ]),
    ("bmw-x1", "BMW", "X1 sDrive18i", "Normal", 2016, 2025, 136, 203, 9.6, 6.2, 14800, 33500, [
        ("Üst Motor Takozu", "1.5L 3 silindirli motorda 60-80 bin km civarında takoz değişimi gerekebilir.", "Orta"),
    ]),

    # ======================== MERCEDES-BENZ (Normal & AMG) ========================
    ("mercedes-a200", "Mercedes-Benz", "A 200 AMG Line", "Normal", 2016, 2025, 163, 225, 8.1, 5.9, 14500, 33500, [
        ("Termostat ve Su Pompası", "1.33 turbo motorda termostat gövdesi sızıntıları görülebilir.", "Orta"),
    ]),
    ("mercedes-a45-amg", "Mercedes-Benz", "AMG A 45 S 4MATIC+", "GT / Sport", 2019, 2025, 421, 270, 3.9, 8.9, 34500, 54000, [
        ("Yüksek Performans Bakımı", "8G-DCT şanzıman ve 4MATIC+ diferansiyel yağ bakımları aksatılmamalıdır.", "Yüksek"),
    ]),
    ("mercedes-c200", "Mercedes-Benz", "C 200 AMG Line", "Normal", 2016, 2025, 184, 239, 7.3, 6.7, 16800, 38500, [
        ("48V Mild-Hybrid Sensörü", "Voltaj sensörü soğuk havalarda geçici uyarı verebilir.", "Orta"),
    ]),
    ("mercedes-c63-amg", "Mercedes-Benz", "AMG C 63 S V8 Biturbo", "GT / Sport", 2016, 2023, 510, 290, 4.0, 10.6, 36500, 62000, [
        ("Yüksek Yakıt & Fren Maliyeti", "V8 motor ve AMG fren/lastik setleri üst segment bakım bütçesi ister.", "Yüksek"),
    ]),
    ("mercedes-e220d", "Mercedes-Benz", "E 220d AMG Line", "Normal", 2016, 2025, 194, 240, 7.3, 5.3, 21500, 45500, [
        ("NOx Sensörü ve AdBlue", "Dizel emisyon sistemindeki NOx sensörleri zamanla arıza kodu verebilir.", "Yüksek"),
    ]),
    ("mercedes-gla", "Mercedes-Benz", "GLA 200 AMG", "Normal", 2016, 2025, 163, 210, 8.7, 6.2, 15500, 35500, [
        ("7G-DCT Rampa Geçişi", "Çift kavrama şanzıman dik rampalarda hafif tereddüt yapabilir.", "Orta"),
    ]),

    # ======================== HYUNDAI & KIA (Normal & N / GT-Line) ========================
    ("hyundai-i10", "Hyundai", "i10 1.2 MPI", "Normal", 2015, 2025, 84, 171, 12.5, 5.2, 6600, 13800, [
        ("AMT Şanzıman Geçişi", "Yarı otomatik versiyonlarda vites geçişinde hafif yığılma hissedilir.", "Düşük"),
    ]),
    ("hyundai-i20-normal", "Hyundai", "i20 1.4 MPI", "Normal", 2015, 2025, 100, 176, 12.9, 6.2, 7800, 15800, [
        ("Şehir İçi Tüketim", "Atmosferik 1.4 motor yoğun trafikte turbo rakiplerinden biraz fazla yakar.", "Düşük"),
    ]),
    ("hyundai-i20-n", "Hyundai", "i20 N 1.6 T-GDI (GT)", "GT / Sport", 2021, 2025, 204, 230, 6.2, 7.0, 21500, 27500, [
        ("Sert Pist Ayarı", "Mekanik kilitli diferansiyel ve sert süspansiyon bozuk yollarda belirgindir.", "Düşük"),
    ]),
    ("hyundai-tucson", "Hyundai", "Tucson 1.6 T-GDI", "Normal", 2016, 2025, 180, 201, 9.0, 7.4, 13800, 29500, [
        ("DCT Şanzıman Isınması", "Dik yokuşlarda ve yoğun dur-kalk trafikte ısınma uyarısı verebilir.", "Orta"),
    ]),
    ("kia-picanto-normal", "Kia", "Picanto 1.0 / 1.2", "Normal", 2015, 2025, 84, 161, 13.4, 5.1, 6400, 13400, [
        ("Küçük Bagaj Hacmi", "Şehir içi pratiktir ancak uzun yolculukta bagaj hacmi sınırlıdır.", "Düşük"),
    ]),
    ("kia-picanto-gt", "Kia", "Picanto GT-Line 1.0 T-GDI", "GT / Sport", 2018, 2025, 100, 180, 10.1, 5.2, 9800, 15600, [
        ("Sert 16 inç Jant Konforu", "GT-Line süspansiyonu bozuk zeminlerde standart modele göre serttir.", "Düşük"),
    ]),
    ("kia-sportage", "Kia", "Sportage 1.6 T-GDI", "Normal", 2016, 2025, 160, 193, 9.4, 6.8, 13200, 28500, [
        ("DCT Kavrama Titremesi", "Dur-kalk şehir içi trafikte düşük hızlarda hafif sarsıntı yapabilir.", "Orta"),
    ]),

    # ======================== AUDI & LAND ROVER ========================
    ("audi-a3", "Audi", "A3 Sportback 35 TFSI", "Normal", 2016, 2025, 150, 224, 8.4, 5.6, 12800, 27800, [
        ("48V Alternatör (Yeni Kasa)", "Mild-hybrid sistemindeki 48V marş jeneratörü arızası görülebilir.", "Yüksek"),
    ]),
    ("audi-s3", "Audi", "S3 Sportback Quattro (GT)", "GT / Sport", 2016, 2025, 310, 250, 4.8, 7.8, 19800, 41500, [
        ("Su Pompası & Haldex Bakımı", "2.0 TFSI devirdaim ve Quattro yağ bakımları düzenli yapılmalıdır.", "Orta"),
    ]),
    ("audi-q3", "Audi", "Q3 35 TFSI", "Normal", 2017, 2025, 150, 207, 9.4, 6.4, 16200, 34500, [
        ("Su Pompası Sızıntısı", "1.5 TFSI motorlarda yüksek kilometrede devirdaim kontrolü önerilir.", "Orta"),
    ]),
    ("range-rover-evoque", "Land Rover", "Range Rover Evoque 2.0", "Normal", 2015, 2025, 180, 205, 9.0, 6.7, 15800, 37500, [
        ("Ingenium Dizel Zincir Sesi", "2.0 dizel motorlarda yağ değişimi gecikirse zincir aşınması riski yüksektir.", "Yüksek"),
        ("Elektronik Uyarılar", "Akü voltajı düştüğünde ekran ve sensör uyarıları belirebilir.", "Orta"),
    ]),
    # ======================== YENİ KKTC MARKALARI (v16) ========================
    ("ford-fiesta", "Ford", "Fiesta 1.0 EcoBoost", "Normal", 2015, 2023, 125, 195, 9.9, 5.2, 7800, 14500, [('Islak Triger Kayışı', '1.0 EcoBoost motorlarda triger kayışı mutlaka orijinal yağ ile zamanında değişmelidir.', 'Yüksek')]),
    ("ford-focus", "Ford", "Focus 1.5 EcoBlue / EcoBoost", "Normal", 2015, 2024, 150, 210, 8.8, 5.6, 9800, 19800, [('Powershift Şanzıman (Eski Kasa)', '2015-2018 otomatik modellerde şanzıman kavrama kontrolü önemlidir.', 'Orta')]),
    ("ford-puma", "Ford", "Puma 1.0 EcoBoost Hybrid", "Hybrid", 2020, 2025, 125, 191, 9.8, 5.4, 16500, 23500, [('Sert Süspansiyon', 'Sportif yol tutuşu nedeniyle kasislerde sert hissedilebilir.', 'Düşük')]),
    ("ford-ranger", "Ford", "Ranger 2.0 EcoBlue 4x4", "Normal", 2016, 2025, 170, 180, 11.4, 8.4, 18500, 34500, [('DPF ve AdBlue Sensörü', 'Kısa mesafe şehir içi kullanımda egzoz emisyon uyarıları verebilir.', 'Orta')]),
    ("mitsubishi-lancer", "Mitsubishi", "Lancer 1.6 MIVEC", "Normal", 2013, 2018, 117, 191, 10.8, 6.4, 7200, 10800, [('Kabin Ses Yalıtımı', 'Yüksek hızlarda motor ve yol sesi kabine yansıyabilir.', 'Düşük')]),
    ("mitsubishi-asx", "Mitsubishi", "ASX 1.6 MIVEC", "Normal", 2015, 2022, 117, 183, 11.5, 6.3, 10200, 16500, [('Multimedya Eskiliği', 'İç mekan tasarımı ve ekranı rakiplerine göre sadedir.', 'Düşük')]),
    ("mitsubishi-outlander-phev", "Mitsubishi", "Outlander 2.4 PHEV Hybrid", "Hybrid", 2016, 2024, 224, 170, 10.5, 3.8, 14500, 27500, [('Batarya Kapasite Düşüşü', 'Yüksek kilometreli eski kasalarda elektrik menzili kısalabilir.', 'Orta')]),
    ("mitsubishi-l200", "Mitsubishi", "L200 2.4 DI-D 4x4", "Normal", 2016, 2025, 181, 179, 10.4, 7.9, 17500, 31500, [('Arka Yaprak Yay Sertliği', 'Kasa boşken arka süspansiyon sert tepki verir.', 'Düşük')]),
    ("lexus-ct200h", "Lexus", "CT 200h 1.8 Hybrid", "Hybrid", 2014, 2021, 136, 180, 10.3, 4.1, 11200, 17800, [('EGR Valfi Kurumlanması', '150 bin km üzerinde EGR temizliği önerilir.', 'Orta')]),
    ("lexus-is300h", "Lexus", "IS 300h 2.5 Hybrid", "Hybrid", 2015, 2023, 223, 200, 8.3, 4.7, 15800, 27500, [('Arka Yaşam Alanı', 'Arkadan itiş şaft tüneli nedeniyle arka orta koltuk dardır.', 'Düşük')]),
    ("lexus-nx300h", "Lexus", "NX 300h 2.5 Hybrid", "Hybrid", 2015, 2024, 197, 180, 9.2, 5.4, 19500, 35500, [('Touchpad Kullanımı', '2015-2021 serilerdeki dokunmatik yüzey alışma süresi ister.', 'Düşük')]),
    ("subaru-impreza", "Subaru", "Impreza 1.6 AWD", "Normal", 2015, 2023, 114, 180, 12.4, 6.6, 9800, 17500, [('Boxer Motor Yağ Kontrolü', 'Sürekli 4x4 yapısı güvenlidir ancak yağ seviyesi düzenli izlenmelidir.', 'Orta')]),
    ("subaru-xv", "Subaru", "XV (Crosstrek) 2.0 AWD", "Normal", 2015, 2024, 150, 194, 10.4, 6.9, 11800, 23500, [('Lineartronic CVT Bakımı', "Şanzıman yağı 60 bin km'de bir yenilenmelidir.", 'Orta')]),
    ("subaru-forester", "Subaru", "Forester 2.0 e-Boxer Hybrid", "Hybrid", 2019, 2025, 150, 188, 11.8, 6.7, 19500, 31500, [('Şehir İçi Tüketim', 'Sürekli AWD nedeniyle diğer hibritlerden biraz daha fazla yakar.', 'Düşük')]),
    ("mini-cooper", "Mini", "Cooper 1.5 Turbo", "Normal", 2015, 2025, 136, 210, 7.9, 5.5, 11500, 24500, [('Üst Motor Takozu', '3 silindirli B38 motorda 60 bin km civarında motor takozu aşınabilir.', 'Orta')]),
    ("mini-countryman", "Mini", "Countryman 1.5 Turbo", "Normal", 2017, 2025, 136, 200, 9.6, 6.1, 15800, 29500, [('Run-Flat Lastik Sertliği', 'Sert yanaklı lastikler bozuk yollarda konforu düşürebilir.', 'Düşük')]),
    ("peugeot-208", "Peugeot", "208 1.2 PureTech", "Normal", 2016, 2025, 100, 188, 9.9, 5.2, 8500, 18500, [('Islak Triger Kayışı (PureTech)', "1.2 PureTech motorlarda triger kayışı 60 bin km'de kontrol edilmelidir.", 'Yüksek')]),
    ("peugeot-2008", "Peugeot", "2008 1.2 PureTech", "Normal", 2017, 2025, 130, 198, 9.1, 5.7, 11800, 22500, [('Islak Triger Kayışı', '1.2 PureTech serisinde doğru viskoziteli yağ kullanımı zorunludur.', 'Yüksek')]),
    ("peugeot-3008", "Peugeot", "3008 1.6 PureTech", "Normal", 2017, 2025, 180, 219, 8.0, 6.5, 16500, 29500, [('Elektronik Ekran Uyarıları', 'Akü zayıfladığında i-Cockpit ekranında geçici sensör uyarıları çıkabilir.', 'Düşük')]),
    ("renault-clio", "Renault", "Clio 1.0 TCe", "Normal", 2016, 2025, 90, 180, 11.8, 5.3, 8200, 16800, [('Multimedya Donması', 'Easy Link ekranı zaman zaman yazılım güncellemesi isteyebilir.', 'Düşük')]),
    ("renault-megane", "Renault", "Megane 1.3 TCe", "Normal", 2017, 2024, 140, 205, 9.2, 5.9, 11800, 21500, [('Termostat Gövdesi', '1.3 TCe motorda plastik termostat yuvası sızıntı kontrolü ister.', 'Orta')]),
    ("mg-zs", "MG", "ZS 1.5 / Hybrid+", "Hybrid", 2020, 2025, 194, 168, 8.7, 5.1, 14500, 21500, [('Yedek Parça Bekleme Süresi', "Bazı kaporta parçaları KKTC'de siparişle gelebilir.", 'Orta')]),
    ("byd-atto3", "BYD", "Atto 3 Elektrikli", "Hybrid", 2023, 2025, 204, 160, 7.3, 1.8, 24500, 29500, [('Hızlı Şarj Altyapısı', "KKTC'de uzun yol öncesi şarj istasyonu planlaması gerekir.", 'Düşük')]),
]


def seed_database(reset: bool = False) -> None:
    """
    Veritabanını KKTC'de popüler 12 marka, 72 benzersiz model/versiyon (Normal, Hybrid, GT/Sport)
    ve 2013-2025 arası geniş üretim yıllarıyla doldurur.
    """
    app = create_app()

    with app.app_context():
        if reset:
            CarReport.query.delete()
            ChronicIssue.query.delete()
            Car.query.delete()
            db.session.commit()

        added_count = 0
        for spec in KKTC_CATALOG_SPECS:
            (
                slug, brand, model, trim_type,
                y_start, y_end, base_hp, base_speed,
                base_z100, base_fuel, p_start, p_end, issues
            ) = spec

            year_rows = _expand_years(
                y_start, y_end, base_hp, base_speed, base_z100, base_fuel, p_start, p_end
            )

            for year, hp, speed, z100, fuel, price in year_rows:
                # Her model/versiyon ve kasa/nesil için kendi benzersiz WebP fotoğraf rotası
                gen_code = get_generation_code(slug, year)
                gen_slug_key = build_generation_slug_key(slug, gen_code, year)
                image_endpoint = f"/car-image/{gen_slug_key}"
                existing = Car.query.filter_by(brand=brand, model=model, year=year).first()
                if existing:
                    existing.image_url = image_endpoint
                    existing.trim_type = trim_type
                    existing.price = price
                    continue

                new_car = Car(
                    brand=brand,
                    model=model,
                    trim_type=trim_type,
                    generation_code=get_generation_code(slug, year),
                    year=year,
                    status="approved",
                    source="official",
                    horsepower=hp,
                    top_speed=speed,
                    zero_to_hundred=z100,
                    fuel_consumption=fuel,
                    price=price,
                    image_url=image_endpoint,
                    # Kasa ve üretim yılına göre doğrulanmış GERÇEK kronik sorunları bağlar
                    chronic_issues=[
                        ChronicIssue(title=t, description=d, severity=s)
                        for t, d, s in get_real_chronic_issues(slug, year)
                    ],
                )
                db.session.add(new_car)
                added_count += 1

        db.session.commit()
        print(f"KKTC veritabanı hazır: {len(KKTC_CATALOG_SPECS)} versiyon, {added_count} yıllık araç kaydı yüklendi.")


if __name__ == "__main__":
    should_reset = "--reset" in sys.argv
    seed_database(reset=should_reset)

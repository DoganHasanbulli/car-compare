"""
KKTC kataloğundaki tüm modeller için kasa ve motor koduna göre doğrulanmış
GERÇEK mekanik, şanzıman, hibrit ve elektronik kronik sorun veritabanı.

Kurallar:
- Yalnızca ilgili motor/şanzıman/kasa serisinde gerçekten yaygın görülen teknik arızalar yazılır.
- 'Arka koltuk dar', 'multimedya eski', 'sert süspansiyon' gibi subjektif yorumlar yer almaz.
- Bilinen majör bir kronik arızası olmayan güvenilir motor/kasalarda boş liste ([]) döndürülür.
"""

# Biçim: base_slug -> [(başlangıç_yılı, bitiş_yılı, [(Başlık, Açıklama, Ciddiyet), ...]), ...]
REAL_CHRONIC_ISSUES: dict[str, list[tuple[int, int, list[tuple[str, str, str]]]]] = {
    # ======================== SUZUKI ========================
    "suzuki-swift-normal": [
        (2013, 2016, [
            ("CVT Şanzıman Rulman Uğultusu (ZC72S)", "Jatco CVT7 şanzımanlı 2013-2016 kasalarda yağ değişimi ihmal edilirse 120.000 km sonrası rulman sesi görülebilir.", "Orta"),
        ]),
        (2017, 2026, []),
    ],
    "suzuki-swift-hybrid": [
        (2018, 2026, [
            ("12V SHVS Lityum Akü Zayıflaması", "Start-Stop ve hafif hibrit destek sisteminde 5-6 yıl sonrası lityum batarya veya AGM akü uyarısı görülebilir.", "Düşük"),
        ]),
    ],
    "suzuki-swift-sport": [
        (2018, 2026, [
            ("K14C Turbo Wastegate Çubuğu Sesi", "1.4 Boosterjet motorda soğuk çalıştırmada turbo aktüatör/wastegate çubuğunda metalik tıkırtı oluşabilir.", "Düşük"),
        ]),
    ],
    "suzuki-vitara-normal": [(2015, 2020, [])],
    "suzuki-vitara-turbo": [
        (2017, 2026, [
            ("K14C Turbo Wastegate Tıkırtısı", "1.4 Boosterjet motorda yüksek kilometrede turbo wastegate bağlantısında boşluk ve ses oluşabilir.", "Düşük"),
        ]),
    ],
    "suzuki-ignis-normal": [(2016, 2020, [])],
    "suzuki-ignis-hybrid": [
        (2020, 2026, [
            ("SHVS Start-Stop Akü Uyarısı", "Kısa mesafe kullanımda 12V yardımcı akü voltajı düşerse Start-Stop devre dışı kalabilir.", "Düşük"),
        ]),
    ],
    "suzuki-baleno": [(2016, 2021, [])],
    "suzuki-jimny": [
        (2019, 2026, [
            ("Ön Aks / Kingpin Rulman Titremesi (Death Wobble)", "JB74 sabit aks yapısında 60-80 km/s hızlarda direksiyon titremesi görülürse kingpin rulmanları ve panhard burçları kontrol edilmelidir.", "Orta"),
        ]),
    ],

    # ======================== MAZDA ========================
    "mazda-demio-normal": [
        (2013, 2021, [
            ("i-Stop Akü & Sensör Uyarısı", "Mazda i-Stop sistemi akü sağlığına hassastır; Q-85 tipi EFB akü zayıfladığında gösterge uyarısı verir.", "Düşük"),
        ]),
    ],
    "mazda-demio-sport": [(2016, 2024, [])],
    "mazda-3-normal": [
        (2014, 2018, [
            ("MZD Connect Ekran Hayalet Dokunma (BM)", "2014-2017 BM kasalarda sıcak iklimde multimedya ekranı kendi kendine dokunma (ghost touch) yapabilir.", "Orta"),
            ("Katlanır Ayna Motor Dişlisi", "Yan ayna katlama mekanizmasındaki plastik dişli zamanla aşınıp aynanın tam açılmamasına yol açabilir.", "Düşük"),
        ]),
        (2019, 2026, []),
    ],
    "mazda-3-turbo": [(2018, 2026, [])],
    "mazda-cx3": [
        (2016, 2020, [
            ("Klima Evaporatör Gaz Kaçağı", "2016-2019 üretimlerinde klima evaporatör peteğinde korozyona bağlı gaz kaçağı raporlanmıştır.", "Orta"),
        ]),
        (2021, 2026, []),
    ],
    "mazda-cx5": [
        (2015, 2017, [
            ("Katlanır Ayna Dişlisi & Gündüz LED'i (KE)", "KE makyajlı kasada katlanır ayna dişlisi ve far içi gündüz LED sürücüsü arızası görülebilir.", "Düşük"),
        ]),
        (2018, 2026, [
            ("Silindir Kapatma Külbütör Yazılımı (KF 2018-2019)", "2018-2019 2.0/2.5 Skyactiv-G modellerde silindir kapatma (cylinder deactivation) yazılım güncellemesi kontrol edilmelidir.", "Orta"),
        ]),
    ],
    "mazda-6": [
        (2015, 2023, [
            ("MZD Connect Ekran Katman Ayrılması", "Sıcak iklimde (KKTC güneşi) 2015-2018 ekranlarda dokunmatik katman çatlaması görülebilir.", "Düşük"),
        ]),
    ],
    "mazda-mx5": [
        (2016, 2018, [
            ("Manuel Şanzıman 2./3. Vites Dişlisi (ND1)", "2016-2017 ilk üretim ND1 manuel şanzımanlarda yüksek zorlamada vites dişlisi aşınması raporlanmıştır; 2018 sonrası revize edilmiştir.", "Orta"),
        ]),
        (2019, 2026, []),
    ],

    # ======================== TOYOTA ========================
    "toyota-vitz-normal": [
        (2013, 2016, [
            ("1NR-FE Motor Yağ Eksiltme (Eski Seri)", "2013-2015 erken dönem 1.3 1NR-FE motorlarda segman kurumlanmasına bağlı yağ tüketimi artışı görülebilir.", "Orta"),
        ]),
        (2017, 2021, []),
    ],
    "toyota-vitz-rs": [(2015, 2020, [])],
    "toyota-passo": [
        (2014, 2022, [
            ("1KR-FE 3 Silindir Motor Takozu Titreşimi", "3 silindirli 1.0 motorda rölantide motor takozları 80-100 bin km civarında sertleşip titreşimi kabine iletebilir.", "Düşük"),
        ]),
    ],
    "toyota-aqua-hybrid": [
        (2014, 2020, [
            ("Hibrit Batarya Hücre Dengesizliği (NHP10)", "150.000 km veya 8-10 yaş üzerindeki NHP10 kasalarda NiMH batarya modüllerinde zayıflama ve P0A80 hata kodu görülebilir.", "Yüksek"),
            ("ABS Fren Aktüatörü / Hidrofor Sesi", "Yüksek kilometreli NHP10 modellerde fren hidrolik pompası sık devreye giriyorsa aktüatör aşınması başlayabilir.", "Orta"),
            ("EGR Valfi & Emme Manifoldu Kurumlanması", "150.000 km üzeri 1NZ-FXE motorlarda EGR kanallarında kurum birikmesi rölanti sarsıntısına yol açar.", "Orta"),
        ]),
        (2021, 2026, []),
    ],
    "toyota-yaris-hybrid": [
        (2017, 2019, [
            ("Hibrit Batarya Soğutma Fanı Tozlanması (XP130)", "Arka koltuk altındaki batarya soğutma filtresi temizlenmezse sıcak iklimde batarya ısınmasına yol açar.", "Düşük"),
        ]),
        (2020, 2026, []),
    ],
    "toyota-gr-yaris": [
        (2020, 2026, [
            ("Arka Diferansiyel / Kavrama Isınması (Pist Kullanımı)", "Yoğun pist kullanımında GR-FOUR transfer kavraması aşırı ısınıp geçici olarak 2WD moduna geçebilir.", "Düşük"),
        ]),
    ],
    "toyota-corolla-normal": [(2014, 2021, [])],
    "toyota-corolla-hybrid": [
        (2018, 2025, [
            ("12V Yardımcı Akü Boşalması", "Araç uzun süre park halinde bırakılırsa küçük kapasiteli 12V akü çabuk boşalabilir.", "Düşük"),
        ]),
    ],
    "toyota-chr-hybrid": [
        (2017, 2025, [
            ("12V Yardımcı Akü Zayıflaması", "2017-2021 üretimlerinde fabrika çıkışı 12V akü sıcak iklimde 3-4 yıl içinde voltaj düşüklüğü yapabilir.", "Düşük"),
        ]),
    ],
    "toyota-rav4-hybrid": [
        (2019, 2022, [
            ("Arka Elektrik Motoru Yüksek Voltaj Kablo Korozyonu (Cablegate)", "2019-2022 AWD hibrit modellerde arka aks altındaki yüksek voltaj konnektöründe nem/tuz korozyonu görülebilir; Toyota 2023'te muhafazayı revize etti.", "Orta"),
        ]),
        (2023, 2026, []),
    ],
    "toyota-hilux": [
        (2016, 2020, [
            ("2GD-FTV DPF Tıkanması & Enjektör Şakırtısı", "2016-2019 2.4 D-4D motorlarda kısa mesafe şehir içi kullanımda DPF rejenerasyon arızası görülebilir.", "Orta"),
        ]),
        (2021, 2026, []),
    ],
    "toyota-gt86": [
        (2014, 2020, [
            ("FA20 Motor Yüksek Basınç Yakıt Pompası Sesi", "Boxer FA20 motorda yakıt pompasında karakteristik cırcır sesi (cricket noise) oluşabilir; mekanik arıza değildir ancak kroniktir.", "Düşük"),
            ("Debriyaj Bilyası (Throw-out Bearing) Aşınması", "Manuel şanzımanlı 2014-2017 modellerde 70-90 bin km civarında debriyaj bilyası ses yapabilir.", "Orta"),
        ]),
        (2021, 2026, [
            ("FA24 Karter Silikon Kalıntısı (GR86)", "2022-2023 ilk üretim GR86'larda aşırı RTV silikonun yağ süzgecine kaçması riski servis kontrolü gerektirir.", "Orta"),
        ]),
    ],

    # ======================== HONDA ========================
    "honda-fit-normal": [
        (2014, 2021, [
            ("CVT Şanzıman Yağ Hassasiyeti (GK)", "Honda HCF-2 orijinal CVT yağı her 40.000 km'de değişmezse kalkışta titreme (judder) oluşabilir.", "Orta"),
        ]),
    ],
    "honda-fit-hybrid": [
        (2016, 2019, [
            ("i-DCD 7 İleri Çift Kavrama Şanzıman Aktüatörü (GP5)", "2014-2019 GP5 hibrit kasalarda i-DCD kuru çift kavrama aktüatör yağı/debriyajı sıcak trafikte ısınma ve sarsıntı yapabilir.", "Yüksek"),
        ]),
        (2020, 2026, []),
    ],
    "honda-fit-rs": [
        (2015, 2019, [
            ("L15B Direkt Enjeksiyon Emme Sübap Kurumu", "Direkt enjeksiyonlu 1.5 motorda 100.000 km sonrası emme sübaplarında kurum birikmesi performans düşüklüğü yapabilir.", "Düşük"),
        ]),
        (2020, 2023, []),
    ],
    "honda-vezel-normal": [
        (2015, 2021, [
            ("CVT Şanzıman Basınç Sensörü & Yağ Bakımı (RU)", "RU kasada 40.000 km aralıkla orijinal HCF-2 yağı yenilenmezse şanzıman titremesi görülebilir.", "Orta"),
        ]),
    ],
    "honda-vezel-hybrid": [
        (2016, 2020, [
            ("i-DCD Çift Kavrama Debriyaj & Aktüatör (RU3)", "2014-2020 RU3 hibritlerde i-DCD 7 ileri şanzıman aktüatör hidroliği ve kavraması KKTC sıcağında yoğun trafikte hassastır.", "Yüksek"),
        ]),
        (2021, 2026, []),
    ],
    "honda-civic-normal": [
        (2016, 2020, [
            ("Klima Kondenseri Gaz Kaçağı (FC)", "10. nesil (FC) Civic'lerde klima kondenserinde korozyona bağlı gaz kaçağı fabrika geri çağırması kapsamında bilinen kroniktir.", "Orta"),
            ("1.5 Turbo Yağa Yakıt Karışması (Soğuk Kısa Mesafe)", "2016-2018 1.5 VTEC Turbo'larda çok kısa mesafe kullanımda yağ seviyesi kontrol edilmelidir.", "Düşük"),
        ]),
        (2021, 2024, [
            ("Elektrikli Direksiyon Kutusu Sıkışması (FL 2022-2024)", "11. nesil Civic'lerde uzun yolda direksiyonda hafif takılma hissi (sticky steering) için Honda geri çağırma yayınlamıştır.", "Orta"),
        ]),
    ],
    "honda-civic-typer": [
        (2017, 2021, [
            ("2. Vites Senkromeç Sürtmesi (FK8)", "FK8 Type R'da yüksek devirde 1'den 2'ye hızlı geçişlerde şanzıman senkromeç cırtlaması bilinen bir durumdur.", "Orta"),
        ]),
        (2022, 2025, []),
    ],
    "honda-crv-hybrid": [(2019, 2025, [])],

    # ======================== NISSAN ========================
    "nissan-note-normal": [
        (2014, 2020, [
            ("Jatco CVT7 Şanzıman Isınması & Rulman (E12)", "E12 benzinli Note'larda CVT şanzıman yağı (NS-3) her 40-50 bin km'de değişmezse şanzıman selenoidi ve kasnak aşınması yaşanabilir.", "Yüksek"),
        ]),
    ],
    "nissan-note-epower": [
        (2017, 2025, [
            ("HR12DE Jeneratör Motor Takozu & Bobin", "e-Power sisteminde CVT şanzıman yoktur; ancak 100.000 km üzeri ateşleme bobinleri ve motor takozu kontrol edilmelidir.", "Düşük"),
        ]),
    ],
    "nissan-note-nismo": [
        (2016, 2022, [
            ("Süperşarj Kayışı & Gergi Bilyası (E12 DIG-S)", "Kompresörlü versiyonlarda kayış gergi bilyası ve elektrikli manyetik kavrama kontrol edilmelidir.", "Orta"),
        ]),
    ],
    "nissan-march": [
        (2013, 2021, [
            ("Jatco CVT7 Şanzıman Hassasiyeti (K13)", "K13 March'ta CVT şanzıman yağı ihmal edildiğinde kalkışta silkelenme ve arıza kodu oluşabilir.", "Yüksek"),
        ]),
    ],
    "nissan-juke-normal": [
        (2015, 2019, [
            ("1.2 DIG-T (HRA2DDT) Triger Zinciri & Yağ Tüketimi (F15)", "2015-2019 1.2 turbo motorlarda triger zinciri uzaması ve aşırı yağ eksiltme ciddi bilinen kroniktir.", "Yüksek"),
            ("Jatco CVT Şanzıman Arızası (F15)", "F15 kasa otomatik Juke'larda CVT şanzıman ömrü bakım geçmişine çok bağlıdır.", "Yüksek"),
        ]),
        (2020, 2024, [
            ("1.0 DIG-T 7 İleri DCT Kavrama Kalibrasyonu (F16)", "F16 kasada düşük hızlarda çift kavrama şanzıman yazılım güncellemesi gerekebilir.", "Düşük"),
        ]),
    ],
    "nissan-juke-nismo": [
        (2015, 2019, [
            ("MR16DDT Triger Zinciri & Yüksek Basınç Yakıt Sensörü", "1.6 turbo motorda yüksek kilometrede yakıt basınç sensörü sızıntısı ve zincir gergisi kontrol edilmelidir.", "Orta"),
        ]),
    ],
    "nissan-qashqai": [
        (2016, 2018, [
            ("1.2 DIG-T Motor Yağ Yakma & Zincir (J11)", "2016-2018 1.2 DIG-T versiyonlarda yüksek yağ tüketimi ve triger zinciri gergisi kroniktir.", "Yüksek"),
        ]),
        (2019, 2025, [
            ("1.3 DIG-T Plastik Termostat Gövdesi Sızıntısı", "Mercedes-Renault ortak 1.3 turbo motorda plastik termostat yuvasında 60-80 bin km civarında soğutma suyu terlemesi görülebilir.", "Orta"),
        ]),
    ],

    # ======================== VOLKSWAGEN ========================
    "vw-polo-normal": [
        (2015, 2025, [
            ("DQ200 7 İleri Kuru Kavrama DSG Mekatronik", "Yoğun şehir içi dur-kalk trafikte 7 ileri kuru kavrama DSG'de mekatronik basınç tüpü ve kavrama aşınması en bilinen kroniktir.", "Yüksek"),
        ]),
    ],
    "vw-polo-gti": [
        (2018, 2025, [
            ("EA888 Su Pompası & Termostat Gövdesi Sızıntısı", "2.0 TSI EA888 motorlarda plastik su pompası/termostat modülünden soğutma suyu kaçağı sık görülür.", "Orta"),
        ]),
    ],
    "vw-golf-normal": [
        (2015, 2019, [
            ("DQ200 7 İleri Kuru Kavrama DSG Mekatronik (Mk7)", "Kuru kavrama DSG şanzımanda kavrama titremesi ve mekatronik basınç tüpü arızası yaygındır.", "Yüksek"),
            ("Su Pompası & Devirdaim Kaçağı", "TSI motorlarda devirdaim/termostat gövdesinden antifriz eksiltme görülebilir.", "Orta"),
        ]),
        (2020, 2025, [
            ("48V Alternatör (eTSI) & Direksiyon Sensörü (Mk8)", "2020-2022 ilk üretim Mk8 eTSI'larda 48V marş-alternatör arızası ve direksiyon/SOS sensör uyarıları raporlanmıştır.", "Orta"),
            ("DQ200 7 İleri DSG Kavrama", "Şehir içi yoğun trafikte kuru kavrama DSG aşınması takip edilmelidir.", "Orta"),
        ]),
    ],
    "vw-golf-gti": [
        (2015, 2025, [
            ("EA888 Termostat & Su Pompası Sızıntısı", "2.0 TSI motorların tamamında termostat/su pompası gövdesinden antifriz kaçağı bilinen en yaygın kroniktir.", "Orta"),
            ("Emme Sübaplarında Karbon Birikimi", "Direkt enjeksiyonlu EA888'de 90-100 bin km sonrası ceviz kabuğu (walnut blasting) temizliği gerekebilir.", "Düşük"),
        ]),
    ],
    "vw-golf-r": [
        (2016, 2025, [
            ("EA888 Su Pompası / Termostat Gövdesi", "2.0 TSI yüksek performans motorunda termostat modülü sızıntısı kroniktir.", "Orta"),
            ("Haldex 4Motion Pompa Süzgeci Tıkanması", "Haldex yağı ve pompa süzgeci 50.000 km'de temizlenmezse arka aks çekişi devre dışı kalabilir.", "Orta"),
        ]),
    ],
    "vw-tiguan": [
        (2017, 2025, [
            ("DQ200 / DQ381 DSG Kavrama & Mekatronik", "Ağır SUV kasada özellikle 1.5 TSI kuru kavrama DSG'lerde kavrama ısınması kontrol edilmelidir.", "Orta"),
            ("Panoramik Cam Tavan Tahliye Kanalı Tıkanması", "Tavan giderleri düzenli temizlenmezse yağmurda kabin içine su alma riski vardır.", "Orta"),
        ]),
    ],

    # ======================== BMW ========================
    "bmw-118i": [
        (2015, 2019, [
            ("B38 3 Silindir Motor Takozu & Su Pompası (F20 LCI)", "F20 1.5 3 silindirli B38 motorda 60-80 bin km'de motor takozu yırtılması ve plastik su pompası terlemesi görülür.", "Orta"),
        ]),
        (2020, 2024, [
            ("B38 Üst Motor Takozu (F40)", "Önden çekişli F40 kasada 3 silindirli motorun üst hidrolik takozu 60.000 km civarında aşınabilir.", "Orta"),
        ]),
    ],
    "bmw-m135i": [
        (2019, 2025, [
            ("B48 Yağ Filtresi Kütüğü & Soğutma Flanşı", "Yüksek güçlü B48 motorda plastik yağ filtresi gövdesinden soğutma suyu veya yağ terlemesi görülebilir.", "Orta"),
        ]),
    ],
    "bmw-320i": [
        (2015, 2018, [
            ("N13 / N20 Plastik Soğutma Flanşı & Zincir Gergisi (F30)", "F30 kasalarda soğutma sistemi plastik boruları kırılganlaşır; N20 motorlarda 100.000 km üzeri triger zincir kılavuzu kontrol edilmelidir.", "Yüksek"),
            ("Külbütör Kapağı Yağ Terlemesi", "Yüksek ısı nedeniyle külbütör contasında yağ sızıntısı yaygındır.", "Orta"),
        ]),
        (2019, 2025, [
            ("B48 Yağ Filtresi Kütüğü & Soğutma Suyu Kaçağı (G20)", "G20 B48 motor mekanik olarak çok sağlamdır; ancak 70-100 bin km arasında plastik yağ filtresi kütüğü ve hortum bağlantıları kontrol edilmelidir.", "Orta"),
        ]),
    ],
    "bmw-m340i": [
        (2019, 2025, [
            ("B58 Yağ Pompası (2020 İlk Seri) & Soğutma Genleşme Tankı", "B58 motor son derece dayanıklıdır; yalnızca soğutma genleşme kabı kapağı/hortumları ve 2020 ilk üretimlerde yağ pompası basıncı takip edilmelidir.", "Düşük"),
        ]),
    ],
    "bmw-x1": [
        (2016, 2025, [
            ("B38 Üst Motor Takozu Yırtılması (F48)", "Önden çekişli X1'lerde sağ üst hidrolik motor takozu 50-70 bin km'de yırtılıp kalkışta vuruntu yapabilir.", "Orta"),
        ]),
    ],

    # ======================== MERCEDES-BENZ ========================
    "mercedes-a200": [
        (2016, 2017, [
            ("M270 Termostat & Su Pompası Arızası (W176)", "W176 kasada termostat sensörü arızası ve motor arıza ışığı yakması yaygındır.", "Orta"),
        ]),
        (2018, 2025, [
            ("M282 1.33 Turbo Termostat Gövdesi & 7G-DCT Kavrama (W177)", "Renault ortak 1.33 motorda plastik termostat yuvasında su sızıntısı ve soğukta 7G-DCT vites geçiş sertliği görülebilir.", "Orta"),
        ]),
    ],
    "mercedes-a45-amg": [
        (2019, 2025, [
            ("8G-DCT Şanzıman Yağ & Diferansiyel Bakımı", "Yüksek tork altında şanzıman yağı ve arka diferansiyel kavraması bakım aralıklarına uyulmazsa aşırı ısınma yapabilir.", "Orta"),
        ]),
    ],
    "mercedes-c200": [
        (2016, 2021, [
            ("M274 Eksantrik Dişlisi & NOx Sensörü (W205)", "W205 benzinli M274 motorda soğuk çalıştırmada eksantrik dişlisi sesi ve egzoz NOx sensörü arızası bilinir.", "Orta"),
        ]),
        (2022, 2025, [
            ("48V Hafif Hibrit Akü & MBUX Yazılım (W206)", "2022-2023 ilk W206 kasalarda 48V sistem ve ekran yazılım güncellemeleri gerekebilir.", "Orta"),
        ]),
    ],
    "mercedes-c63-amg": [
        (2016, 2023, [
            ("M177 V8 Ateşleme Bobinleri & Aktif Motor Takozları", "4.0 V8 Biturbo motorda yüksek ısıya bağlı ateşleme bobinleri ve elektronik motor takozları 60-80 bin km'de arıza verebilir.", "Yüksek"),
        ]),
    ],
    "mercedes-e220d": [
        (2016, 2025, [
            ("OM654 AdBlue Pompası & NOx Sensörü (W213)", "2.0 dizel OM654 motor çok dayanıklıdır ancak egzoz NOx sensörü ve AdBlue enjektör kristalleşmesi sık görülür.", "Orta"),
        ]),
    ],
    "mercedes-gla": [
        (2016, 2019, [
            ("M270 Termostat Gövdesi (X156)", "X156 kasada termostat arızası ve soğutma suyu uyarısı bilinen kroniktir.", "Orta"),
        ]),
        (2020, 2025, [
            ("M282 Termostat Yuvası Sızıntısı (H247)", "1.33 turbo motorda termostat yuvası su terlemesi kontrol edilmelidir.", "Orta"),
        ]),
    ],

    # ======================== HYUNDAI & KIA ========================
    "hyundai-i10": [(2015, 2025, [])],
    "hyundai-i20-normal": [(2015, 2025, [])],
    "hyundai-i20-n": [
        (2021, 2025, [
            ("Yüksek Basınç Yakıt Pompası (HPFP)", "1.6 T-GDI performans motorunda nadir de olsa yüksek basınç yakıt pompası geri çağırması/değişimi raporlanmıştır.", "Düşük"),
        ]),
    ],
    "hyundai-tucson": [
        (2016, 2025, [
            ("7 İleri Kuru Kavrama DCT Isınma Uyarısı", "Yoğun yokuş ve dur-kalk trafikte 7 ileri kuru tip DCT şanzıman aşırı ısınma uyarısı verip kavrama aşındırabilir.", "Yüksek"),
        ]),
    ],
    "kia-picanto-normal": [(2015, 2025, [])],
    "kia-picanto-gt": [
        (2018, 2025, [
            ("1.0 T-GDI Turbo Aktüatör & Ateşleme Bobini", "3 silindirli 1.0 turbo motorda yüksek kilometrede ateşleme bobini teklemesi görülebilir.", "Düşük"),
        ]),
    ],
    "kia-sportage": [
        (2016, 2025, [
            ("7 İleri Kuru Kavrama DCT Isınma & Kavrama", "Tucson ile aynı 7 ileri kuru DCT şanzımanı kullanır; şehir içi yoğun trafikte kavrama ömrü takip edilmelidir.", "Yüksek"),
        ]),
    ],

    # ======================== AUDI & LAND ROVER ========================
    "audi-a3": [
        (2016, 2025, [
            ("DQ200 7 İleri S-Tronic (DSG) Mekatronik & Kavrama", "VW grubu 7 ileri kuru kavrama S-Tronic şanzımanda mekatronik basınç tüpü ve kavrama aşınması yaygındır.", "Yüksek"),
            ("Su Pompası / Termostat Sızıntısı", "1.4 / 1.5 TFSI motorlarda devirdaim ünitesinden antifriz kaçağı görülebilir.", "Orta"),
        ]),
    ],
    "audi-s3": [
        (2016, 2025, [
            ("EA888 Su Pompası & Haldex Pompa Süzgeci", "2.0 TFSI su pompası sızıntısı ve Quattro (Haldex) pompa süzgeci tıkanması düzenli kontrol ister.", "Orta"),
        ]),
    ],
    "audi-q3": [
        (2017, 2025, [
            ("S-Tronic Kavrama & Sunroof Gider Tıkanması", "Ağır SUV kasada şanzıman kavrama bakımı ve cam tavan tahliye kanallarının temizliği önemlidir.", "Orta"),
        ]),
    ],
    "range-rover-evoque": [
        (2015, 2025, [
            ("2.0 Ingenium Dizel Triger Zinciri Uzaması", "Ingenium 2.0 dizel motorlarda uzun yağ değişim aralıkları nedeniyle triger zinciri aşınması ve kopma riski çok bilinen yüksek maliyetli kroniktir.", "Yüksek"),
            ("DPF Tıkanması & Yağa Mazot Karışması", "Şehir içi kısa mesafe sürüşlerde DPF rejenerasyonu yarım kalıp motor yağına mazot karışabilir.", "Yüksek"),
        ]),
    ],

    # ======================== FORD ========================
    "ford-fiesta": [
        (2015, 2019, [
            ("1.0 EcoBoost Islak Triger Kayışı Dağılması", "Yağ içinde çalışan (wet belt) triger kayışı yanlış yağ veya gecikmiş bakımda parçalanıp yağ süzgecini tıkayabilir; motor hasarına yol açar.", "Yüksek"),
        ]),
        (2020, 2023, [
            ("Yağ Pompası Islak Kayışı (Revize Motor)", "2020 sonrası ana triger zincire döndü ancak yağ pompası hala ıslak kayışlıdır; orijinal Ford 5W-20 yağ şarttır.", "Orta"),
        ]),
    ],
    "ford-focus": [
        (2015, 2018, [
            ("Powershift 6 İleri Kuru Kavrama Şanzıman (Mk3)", "2015-2018 otomatik Mk3 Focus'larda Powershift TCM beyni ve kavrama titremesi çok yaygın bir kroniktir.", "Yüksek"),
        ]),
        (2019, 2024, [
            ("1.5 EcoBlue Eksantrik Zinciri (Mk4 Dizel)", "2019-2021 1.5 EcoBlue dizel motorlarda 7mm eksantrik zinciri aşınması riski vardır; 8mm revize setle değiştirilmesi önerilir.", "Yüksek"),
        ]),
    ],
    "ford-puma": [
        (2020, 2025, [
            ("1.0 EcoBoost Yağ Pompası Islak Kayışı", "Ana triger zincirlidir ancak yağ pompası kayışı orijinal spesifikasyonlu yağ gerektirir.", "Düşük"),
        ]),
    ],
    "ford-ranger": [
        (2016, 2025, [
            ("2.0 EcoBlue Islak Triger Kayışı & AdBlue Enjektörü", "2.0 EcoBlue motorlarda ıslak triger kayışı bakımı ve egzoz AdBlue/DPF sensörleri düzenli takip edilmelidir.", "Yüksek"),
        ]),
    ],

    # ======================== MITSUBISHI ========================
    "mitsubishi-lancer": [(2013, 2018, [])],
    "mitsubishi-asx": [(2015, 2022, [])],
    "mitsubishi-outlander-phev": [
        (2016, 2021, [
            ("PHEV Batarya Kapasite Düşüşü (GF)", "2016-2019 yüksek kilometreli PHEV modellerde batarya SOH değerinin %70 altına düşmesi elektrik menzilini belirgin azaltır.", "Orta"),
        ]),
        (2022, 2024, []),
    ],
    "mitsubishi-l200": [
        (2016, 2025, [
            ("4N15 EGR Valfi & Intercooler Hortumu Çatlaması", "2.4 DI-D turbo dizel motorda yüksek kilometrede intercooler hortumunda yarılma ve EGR kurumlanması görülebilir.", "Orta"),
        ]),
    ],

    # ======================== LEXUS ========================
    "lexus-ct200h": [
        (2014, 2021, [
            ("2ZR-FXE EGR Valfi Kurumlanması & Silindir Kapak Contası", "160.000 km üzeri EGR kanalları temizlenmezse motor hararet yapıp silindir kapak contası yakma riski doğurabilir.", "Orta"),
            ("Hibrit Batarya Yaşlanması", "10 yaş üzerindeki araçlarda NiMH batarya hücre sağlığı test edilmelidir.", "Orta"),
        ]),
    ],
    "lexus-is300h": [(2015, 2023, [])],
    "lexus-nx300h": [(2015, 2024, [])],

    # ======================== SUBARU ========================
    "subaru-impreza": [
        (2015, 2023, [
            ("FB16 Boxer Külbütör Contası Yağ Terlemesi", "Boxer motor mimarisinde 100.000 km sonrası külbütör contalarından yağ terlemesi görülebilir.", "Orta"),
        ]),
    ],
    "subaru-xv": [
        (2015, 2024, [
            ("Lineartronic CVT Selenoid Valfi & Yağ Bakımı", "CVT şanzıman yağı 60.000 km'de yenilenmezse valf gövdesi tork konvertör kilitleme selenoidi (P2764) arızası verebilir.", "Orta"),
        ]),
    ],
    "subaru-forester": [
        (2019, 2025, [
            ("Termal Kontrol Valfi (TCV) Arızası (SK 2019-2021)", "2019-2021 SK kasalarda elektrikli termal kontrol valfi arızası (P26A3/P26A5) bilinen ve uzatılmış garantiye alınan kroniktir.", "Orta"),
        ]),
    ],

    # ======================== MINI ========================
    "mini-cooper": [
        (2015, 2025, [
            ("B38 Sağ Üst Hidrolik Motor Takozu (F56)", "BMW B38 1.5 turbo motorda sağ üst motor takozu 50-70 bin km'de yırtılıp motor sallantısına yol açar.", "Orta"),
            ("Yağ Filtresi Kütüğü Sızıntısı", "Plastik yağ filtresi kütüğünden soğutma suyu veya yağ kaçağı 80.000 km sonrası sık görülür.", "Orta"),
        ]),
    ],
    "mini-countryman": [
        (2017, 2025, [
            ("B38 Üst Motor Takozu & Yağ Filtresi Kütüğü (F60)", "Ağır Countryman kasasında B38 motor takozu ve plastik yağ filtresi kütüğü sızıntısı bilinen kroniklerdir.", "Orta"),
        ]),
    ],

    # ======================== PEUGEOT ========================
    "peugeot-208": [
        (2016, 2023, [
            ("1.2 PureTech Islak Triger Kayışı Dağılması", "Yağ içinde çalışan triger kayışı zamanla parçalanıp yağ pompasını ve fren vakum pompasını tıkayabilir; en kritik kroniktir.", "Yüksek"),
            ("Yüksek Motor Yağı Tüketimi", "80.000 km sonrası segman aşınmasına bağlı aşırı yağ eksiltme görülebilir.", "Orta"),
        ]),
        (2024, 2025, []),
    ],
    "peugeot-2008": [
        (2017, 2023, [
            ("1.2 PureTech Islak Triger Kayışı Dağılması", "1.2 PureTech motorda yağ içi triger kayışı düzenli genişlik testi ile kontrol edilmeli ve 60.000 km civarında yenilenmelidir.", "Yüksek"),
        ]),
        (2024, 2025, []),
    ],
    "peugeot-3008": [
        (2017, 2025, [
            ("1.6 PureTech (EP6) Külbütör Kapağı & Yüksek Basınç Yakıt Pompası", "1.6 turbo benzinli motorda yüksek kilometrede yüksek basınç yakıt pompası ve külbütör diyaframı arızası görülebilir.", "Orta"),
        ]),
    ],

    # ======================== RENAULT ========================
    "renault-clio": [
        (2016, 2025, [
            ("1.0 TCe Turbo Wastegate Çubuğu Sesi", "1.0 TCe motorda gazdan ayak çekildiğinde turbo wastegate bağlantısında metalik zırıltı sesi oluşabilir.", "Düşük"),
        ]),
    ],
    "renault-megane": [
        (2017, 2024, [
            ("1.3 TCe Plastik Termostat Gövdesi Sızıntısı", "1.3 TCe motorda plastik termostat yuvası çatlayıp soğutma suyu kaçırabilir; hararet riskine karşı takip edilmelidir.", "Yüksek"),
            ("EDC Çift Kavrama Şanzıman Isınması", "Yoğun şehir içi dur-kalk trafikte EDC kavrama aşınması görülebilir.", "Orta"),
        ]),
    ],

    # ======================== MG & BYD ========================
    "mg-zs": [
        (2020, 2025, [
            ("12V Akü & Gösterge Elektronik Uyarıları", "Akü voltajı düştüğünde gösterge panelinde geçici sürücü destek sensörü uyarıları belirebilir.", "Düşük"),
        ]),
    ],
    "byd-atto3": [(2023, 2025, [])],
}


def get_real_chronic_issues(base_slug: str, year: int) -> list[tuple[str, str, str]]:
    """
    Verilen araç modeli ve üretim yılı için o kasa/motora özel gerçek kronik sorunları döndürür.
    Eşleşen kasa/motorda bilinen ciddi bir kronik arıza yoksa boş liste ([]) döner.
    """
    ranges = REAL_CHRONIC_ISSUES.get(base_slug, [])
    for start_y, end_y, issues in ranges:
        if start_y <= year <= end_y:
            return issues
    return []

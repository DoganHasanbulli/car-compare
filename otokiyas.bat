@echo off
chcp 65001 >nul
setlocal
REM ============================================================
REM OtoKıyas KKTC - Tek Dosya Otomatik Kurulum ve Başlatıcı (v22)
REM Kasa/Motor Bazlı Gerçek Kronikler + Modern Ana Sayfa
REM ============================================================

echo ============================================================
echo   OtoKiyas KKTC - Gercek Kronikler & Modern Ana Sayfa (v22)
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [HATA] Python bulunamadi! Lutfen Python kurup PATH'e ekleyin.
    pause
    exit /b 1
)

if not exist "venv\Scripts\activate.bat" goto :DO_SETUP
if not exist ".kurulum_v22_ok" goto :DO_SETUP
if not exist "instance\cars.db" goto :DO_SETUP
goto :START_APP

:DO_SETUP
echo [1/4] Sanal ortam (venv) hazirlaniyor...
if not exist "venv\Scripts\activate.bat" (
    python -m venv venv
)

echo [2/4] .env yapilandirma dosyasi kontrol ediliyor...
if not exist ".env" (
    copy .env.example .env >nul
)

echo [3/4] Gerekli Python kutuphaneleri kontrol ediliyor...
call venv\Scripts\activate.bat
pip install -r requirements.txt

echo [4/4] Veritabani ve kasa/motor bazli gercek kronik sorunlar guncelleniyor...
if not exist "instance\cars.db" (
    python seed.py --reset
) else (
    python update_chronic_issues.py
)

echo v22 > .kurulum_v22_ok
echo.
echo [TAMAM] v22 kurulumu basariyla tamamlandi!
echo.

:START_APP
call venv\Scripts\activate.bat
echo Flask sunucusu baslatiliyor: http://127.0.0.1:5000
echo.
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:5000"
python run.py
pause

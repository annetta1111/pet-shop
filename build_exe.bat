@echo off
cd /d "%~dp0"
python -m pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "ZooShop" --add-data ".env;." main.py
echo.
echo Готово: dist\ZooShop.exe
pause

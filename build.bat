@echo off
py -m pip install pygame numpy pyinstaller
py -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name GBAPlayer ^
  --add-binary "runtime\mgba_libretro.dll;runtime" ^
  display.py

echo.
echo Готовая папка: dist\GBAPlayer
pause

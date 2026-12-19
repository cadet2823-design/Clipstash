@echo off
REM Builds a standalone ClipStash.exe (no Python needed to run it)
pip install pyinstaller pillow
pyinstaller --noconsole --onefile --name ClipStash clipstash\__main__.py --paths .
echo Done. Your app is in dist\ClipStash.exe

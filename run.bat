@echo off
cd /d "%~dp0backend"
start "Backend (Django)" cmd /k "venv\Scripts\activate.bat && python manage.py runserver"

cd /d "%~dp0frontend"
start "Frontend (Angular)" cmd /k "ng serve --host 0.0.0.0"

echo Backend:  http://localhost:8000/admin/
echo Frontend: http://localhost:4200

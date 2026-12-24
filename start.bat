@echo off
REM Installs all dependencies (if missing) and starts backend + frontend.
cd /d "%~dp0"

echo === Backend setup ===
cd backend
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
cd ..

echo === Frontend setup ===
cd frontend
call npm install
cd ..

echo === Starting servers ===
start "Backend (Django :8000)" cmd /k "cd /d "%~dp0backend" && call venv\Scripts\activate.bat && python manage.py runserver"
start "Frontend (Angular :4200)" cmd /k "cd /d "%~dp0frontend" && npm start"

echo Backend:  http://localhost:8000
echo Frontend: http://localhost:4200

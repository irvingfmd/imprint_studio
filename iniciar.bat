@echo off
REM Arranca Tonko: backend (Django) y frontend (Vue) en dos ventanas, y abre el navegador.
cd /d "%~dp0"

start "Tonko - Backend" cmd /k "cd backend && venv\Scripts\python manage.py migrate && venv\Scripts\python manage.py runserver 127.0.0.1:8000"
start "Tonko - Frontend" cmd /k "cd frontend && npm run dev"

REM Espera a que el frontend levante antes de abrir la pagina.
timeout /t 8 /nobreak >nul
start http://localhost:5173

@echo off
ECHO ==========================================
ECHO Custody Setup - Windows
ECHO Access Management and Asset Tracking System
ECHO ==========================================
ECHO.

REM Check if Python is installed
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    ECHO Python is not installed! Please install Python 3.9 or higher.
    pause
    exit /b 1
)

ECHO Creating virtual environment...
python -m venv venv
IF ERRORLEVEL 1 (
    ECHO Failed to create virtual environment!
    pause
    exit /b 1
)

ECHO Activating virtual environment...
call venv\Scripts\activate

ECHO Checking environment configuration...
IF NOT EXIST .env (
    ECHO Creating .env for local development with a generated secret key...
    python -c "import secrets; open('.env', 'w').write('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50) + chr(10) + 'DJANGO_DEBUG=True' + chr(10) + 'ALLOWED_HOSTS=localhost,127.0.0.1' + chr(10) + 'REDIS_URL=redis://localhost:6379/0' + chr(10) + 'CELERY_RESULT_BACKEND=django-db' + chr(10))"
    ECHO Created .env - edit it before deploying to production.
)

ECHO Installing dependencies...
pip install -r requirements.txt
IF ERRORLEVEL 1 (
    ECHO Failed to install dependencies!
    pause
    exit /b 1
)

ECHO Running database migrations...
python manage.py migrate
IF ERRORLEVEL 1 (
    ECHO Migration failed!
    pause
    exit /b 1
)

ECHO Creating demo data...
python create_demo_data.py
IF ERRORLEVEL 1 (
    ECHO Demo data creation failed!
    pause
    exit /b 1
)

ECHO.
ECHO ==========================================
ECHO Setup Complete!
ECHO ==========================================
ECHO.
ECHO Access the system:
ECHO   Admin: admin / admin123
ECHO   Tech:  tech / tech123
ECHO.
ECHO Starting server...
python manage.py runserver

pause

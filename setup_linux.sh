#!/bin/bash

echo "=========================================="
echo "Custody Setup - Linux/Mac"
echo "Access Management and Asset Tracking System"
echo "=========================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed! Please install Python 3.9 or higher."
    exit 1
fi

echo "Creating virtual environment..."
python3 -m venv venv
if [ $? -ne 0 ]; then
    echo "Failed to create virtual environment!"
    exit 1
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Checking environment configuration..."
if [ ! -f .env ]; then
    echo "Creating .env for local development with a generated secret key..."
    python -c "
import secrets
with open('.env', 'w') as f:
    f.write('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50) + '\n')
    f.write('DJANGO_DEBUG=True\n')
    f.write('ALLOWED_HOSTS=localhost,127.0.0.1\n')
    f.write('REDIS_URL=redis://localhost:6379/0\n')
    f.write('CELERY_RESULT_BACKEND=django-db\n')
"
    echo "Created .env - edit it before deploying to production."
fi

echo "Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Failed to install dependencies!"
    exit 1
fi

echo "Running database migrations..."
python manage.py migrate
if [ $? -ne 0 ]; then
    echo "Migration failed!"
    exit 1
fi

echo "Creating demo data..."
python create_demo_data.py
if [ $? -ne 0 ]; then
    echo "Demo data creation failed!"
    exit 1
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Access the system:"
echo "  Admin: admin / admin123"
echo "  Tech:  tech / tech123"
echo ""
echo "Starting server..."
python manage.py runserver

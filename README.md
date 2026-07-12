# Custody

[![CI](https://github.com/Dice-wrld/custody/actions/workflows/ci.yml/badge.svg)](https://github.com/Dice-wrld/custody/actions/workflows/ci.yml)

> Know who has what, always.

**Created by:** Amissah Kevin Baiden

---

## Overview

Custody is a role-based asset tracking and accountability system for organizations that issue equipment to staff and need a reliable record of who has what, when it's due back, and what happened to it. It replaces manual sign-out logs with QR-based check-in/check-out, network-assisted asset discovery, and a full audit trail of every action taken in the system.

It started as a field study project auditing equipment-tracking gaps at a broadcast station, then went through a full access-control security audit (see [`SECURITY.md`](SECURITY.md)) and was rebuilt from there as a standalone project.

## Features

### Core Functionality
- **User Authentication:** Role-based access control (Admin, Technician, Supervisor)
- **Asset Management:** Complete equipment lifecycle management
- **Assignment Tracking:** Digital issuance and return workflow, with self-service returns for the person currently holding an asset
- **Network Auto-Detection:** Automatic asset discovery via MAC address scanning
- **Audit Trail:** Comprehensive logging of all system activities, scoped by role
- **Reporting:** CSV export capabilities for inventory and compliance

### Security Features
- Password hashing with Django's built-in security
- Session management and CSRF protection
- Role-based permissions and access control
- IP address logging for all transactions
- Complete audit trail for compliance

### Technical Specifications
- **Framework:** Django 5.2
- **Frontend:** Bootstrap 5 with Crispy Forms
- **Database:** SQLite (development) / PostgreSQL (production)
- **Python:** 3.11+
- **Async:** Celery + Redis for scheduled overdue-asset checks and notifications
- **Network Scanning:** Custom Python scanner with ARP/`ip neigh` detection
- **CI:** GitHub Actions runs migrations, `manage.py check`, and the full test suite (26 tests, including dedicated access-control regression tests) against Postgres on every push/PR

> This project went through a real access-control security audit — see
> [`SECURITY.md`](SECURITY.md) for the findings, severities, and fixes.
> Every fix has a regression test in `tests/test_security_access_control.py`.

---

## Installation

### Prerequisites
- Python 3.9 or higher
- pip package manager
- Virtual environment (recommended)

### Setup Instructions

**Option A — automated (fastest):**

`setup_windows.bat` (Windows) and `setup_linux.sh` (Linux/Mac) handle everything below in one step: create the virtual environment, generate a `.env` with a random secret key, install dependencies, run migrations, and seed demo accounts (`admin`/`admin123`, `tech`/`tech123`).

```bash
git clone https://github.com/Dice-wrld/custody.git
cd custody

# Windows
setup_windows.bat

# Linux/Mac
chmod +x setup_linux.sh
./setup_linux.sh
```

Then skip to step 7 below to start the server.

**Option B — manual (more control, e.g. custom superuser credentials):**

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Dice-wrld/custody.git
   cd custody
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # edit .env and set DJANGO_SECRET_KEY (any random string for local dev),
   # DJANGO_DEBUG=True, ALLOWED_HOSTS=localhost,127.0.0.1
   ```
   The app will refuse to start without `DJANGO_SECRET_KEY` set — this is
   intentional, not a bug.

5. **Initialize database:**
   ```bash
   python manage.py migrate
   ```

6. **Create an account** — either a custom superuser:
   ```bash
   python manage.py createsuperuser
   ```
   or the same demo accounts Option A creates:
   ```bash
   python create_demo_data.py
   ```

7. **Run development server:**
   ```bash
   python manage.py runserver
   ```

8. **Access the application:**
   - URL: http://127.0.0.1:8000
   - Admin: http://127.0.0.1:8000/admin

### Running tests

```bash
pytest -q                    # full suite (30 tests)
pytest tests/test_security_access_control.py -v   # access-control regression tests only
```

---

## Project Structure

```
custody/
├── custody/                # Django project settings
│   ├── settings.py         # Main configuration
│   ├── urls.py            # URL routing
│   ├── wsgi.py            # WSGI entry point
│   └── asgi.py            # ASGI entry point
├── asset_management/       # Main application
│   ├── models.py          # Database models
│   ├── views.py           # Business logic
│   ├── forms.py           # Form definitions
│   ├── urls.py            # App URL patterns
│   ├── admin.py           # Admin configuration
│   └── templates/         # HTML templates
│       └── asset_management/
├── network_scanner/        # Network detection module
│   └── scanner.py         # MAC address scanner
├── static/                # Static assets
│   ├── css/
│   └── js/
├── requirements.txt       # Python dependencies
└── manage.py             # Django management script
```

---

## Usage

### Initial Setup

1. **Login:** Use superuser credentials or create users via admin panel
2. **Create Categories:** Add asset categories (e.g., Laptops, Cameras, Servers)
3. **Add Assets:** Register all IT and broadcast equipment
4. **Configure Network:** Set up subnet for automatic device detection

### Daily Operations

**Issuing Assets:**
- Navigate to asset list
- Select "Issue" on available asset
- Assign to technician with due date
- System logs transaction automatically

**Returning Assets:**
- Go to dashboard or user profile
- Click "Return" on active assignment
- Verify condition and complete return

**Network Scanning:**
- Access Network Scan menu (Admin only)
- Enter subnet (e.g., 192.168.1.0/24)
- System detects devices and updates timestamps
- Missing assets appearing on network are flagged

**Generating Reports:**
- Go to Reports section
- Select report type (Inventory, Assignments)
- Download CSV for external analysis

---

## Security Considerations

- Change default SECRET_KEY in production
- Use HTTPS in production environment
- Regular database backups
- Network scanner requires appropriate permissions
- Monitor audit logs for anomalies

---

## Background

Custody started as a field study auditing equipment-tracking gaps at a broadcast station - manual logbooks, no accountability for who had what, no audit trail. The core problems it solves are general to any organization that issues equipment to staff:

1. **Outdated Tracking:** Replace manual logbooks with a digital system
2. **Access Control:** Clear role-based permissions and accountability
3. **Asset Visibility:** Real-time status tracking and network detection
4. **Audit Compliance:** Comprehensive, role-scoped logging
5. **Missing Device Detection:** Automatic discovery when devices reconnect to the network

It has since gone through a full access-control security audit (see [`SECURITY.md`](SECURITY.md)) and been rebuilt as a standalone personal project.

---

## License

MIT - see [`LICENSE`](LICENSE)

## Contact

**Created by:** Amissah Kevin Baiden

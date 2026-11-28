# Car Sales

A Django web application for browsing cars, creating an account, managing a
profile, placing an order, and viewing order history. The project uses SQLite
for its database and stores uploaded car and profile images in `media/`.

## Requirements

- Python 3.10 or later
- pip

## Setup on Windows

Open PowerShell in the project directory and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in your browser. To create an admin account, run
`python manage.py createsuperuser` and visit
<http://127.0.0.1:8000/admin/>.

If PowerShell blocks virtual-environment activation, run commands using
`.venv\Scripts\python.exe` instead.

## Configuration

The project reads these optional settings from `.env`:

| Variable | Purpose | Local default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Django secret key | Development-only fallback |
| `DJANGO_DEBUG` | Enable Django debug mode | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed host names | Empty |

Use a unique secret key, set `DJANGO_DEBUG=False`, and configure
`DJANGO_ALLOWED_HOSTS` before deploying. Do not commit `.env`.

## Useful commands

```powershell
python manage.py test
python manage.py makemigrations
python manage.py migrate
```

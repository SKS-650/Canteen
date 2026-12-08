# Deployment Guide — Canteen Ordering System

## Quick Start (Development)

```bash
cd h:\canteen
venv\Scripts\activate
python manage.py runserver 0.0.0.0:8000
```

## Production — Waitress (Local Network)

Waitress is a pure-Python WSGI server that runs stably without a terminal window.

### First-time setup

```bash
# 1. Create virtual environment and install dependencies
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# 2. Find your LAN IP
ipconfig
# Look for "IPv4 Address" under Wi-Fi adapter, e.g. 192.168.1.10

# 3. Edit .env — set your LAN IP
#    CAFE_HOST=192.168.1.10

# 4. Apply migrations
python manage.py migrate

# 5. Seed the menu
python manage.py seed_menu

# 6. Create admin superuser
python manage.py createsuperuser

# 7. Collect static files
python manage.py collectstatic --noinput
```

### Run with Waitress

```bash
venv\Scripts\activate
waitress-serve --host=0.0.0.0 --port=8000 canteen.wsgi:application
```

Or double-click `start_server.bat`.

### Access the app

| Surface | URL |
|---|---|
| Customer menu (Table 1) | `http://192.168.1.10:8000/menu/1/` |
| Kitchen display | `http://192.168.1.10:8000/kitchen/` |
| Admin panel | `http://192.168.1.10:8000/admin/` |
| QR codes (login required) | `http://192.168.1.10:8000/staff/qrcodes/` |

Replace `192.168.1.10` with your actual LAN IP from `.env`.

## Notes

- All devices must be on the same Wi-Fi network.
- QR code page requires admin login — go to `/admin/` first.
- To add tables: Admin → Tables → Add Table.
- To toggle item availability: Admin → Menu Items → edit item → uncheck "Is available".
- Language toggle on the customer menu persists via cookie for the session.

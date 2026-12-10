@echo off
echo Starting Canteen Ordering System...
echo.
echo Make sure you have:
echo   1. Activated your virtual environment
echo   2. Set CAFE_HOST in .env to your LAN IP
echo   3. Run: python manage.py migrate
echo   4. Run: python manage.py seed_menu
echo   5. Run: python manage.py createsuperuser (first time only)
echo.
set DJANGO_SETTINGS_MODULE=canteen.settings
python -m waitress --host=0.0.0.0 --port=8000 canteen.wsgi:application
pause

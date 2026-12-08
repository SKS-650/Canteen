# Canteen Ordering System

A local-network web application for the café where customers scan a QR code at their table, browse the menu in English or Nepali, and place orders with quantities. Orders appear in real time on a kitchen display screen with a full status workflow. Staff manage the menu, prices, and tables through Django's built-in admin panel.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Data Models](#data-models)
- [Project Structure](#project-structure)
- [Pages and URLs](#pages-and-urls)
- [Task Breakdown](#task-breakdown)
- [Tech Stack](#tech-stack)
- [Setup and Installation](#setup-and-installation)
- [Deployment on Local Network](#deployment-on-local-network)
- [QR Code Generation](#qr-code-generation)
- [Language Support](#language-support)

---

## Overview

The system has three surfaces:

| Surface | Who uses it | URL |
|---|---|---|
| **Customer Menu** | Café customers on their phones | `/menu/<table_number>/` |
| **Kitchen Display** | Kitchen staff on a screen/tablet | `/kitchen/` |
| **Admin Panel** | Café owner / manager | `/admin/` |

Customers scan a QR code placed at their table. The QR code encodes the table number directly in the URL, so the app knows which table is ordering. They browse the menu, pick items and quantities, and tap **Place Order**. The order instantly appears on the kitchen display screen without any page refresh. Kitchen staff work through orders and mark them In Progress and then Completed. The café owner manages menu items, prices, availability, and table count through the Django admin.

---

## Features

### Customer Facing
- Browse full menu grouped by category (Mo:Mo, Chowmein, Biryani, etc.)
- See item names and prices in NPR
- Adjust quantity for each item with +/− controls
- Running total updates live as items are added
- Place order with one tap — order is linked to their table automatically
- Order confirmation screen after placing an order
- Full English / Nepali language toggle — persists across the session

### Kitchen Display
- Live board of all active orders — new orders appear automatically via Server-Sent Events (no page refresh needed)
- Each order card shows: table number, time placed, item list with quantities
- Status workflow: **Pending → In Progress → Completed**
- Completed orders are removed from the board
- Loads all pending and in-progress orders on page open (no data lost on refresh)

### Admin Panel (Django `/admin/`)
- Add, edit, and delete menu categories with sort order control
- Add, edit, and delete menu items (English name, Nepali name, price, category)
- Toggle item availability — unavailable items are hidden from the customer menu instantly
- Manage tables — add or remove tables; table count is configurable
- View all orders with status filter and timestamps
- View order items as inline rows within each order

### QR Code Generation
- Staff-only page at `/staff/qrcodes/` generates a printable page of QR codes — one per table
- Each QR code encodes the full LAN URL for that table (e.g. `http://192.168.1.10:8000/menu/3/`)
- Print and laminate — place one on each table

---

## Architecture

```
Customer Phone          Kitchen Screen         Admin Browser
(QR → /menu/3/)         (/kitchen/)            (/admin/)
      |                       |                      |
      | POST /order/place/    | GET /kitchen/stream/ | Django Admin CRUD
      |                       | (SSE connection)     |
      ▼                       ▼                      ▼
 ┌─────────────────────────────────────────────────────┐
 │                   Django Views                       │
 │   menu/views.py · order views · kitchen SSE view    │
 └───────────────────────┬─────────────────────────────┘
                         │ Django ORM
                         ▼
                   ┌──────────────┐
                   │  SQLite DB   │
                   └──────────────┘
                         ▲
          SSE event queue│
  (queue.Queue per connected kitchen client)
```

When a customer places an order, the order view:
1. Saves the Order and OrderItems to the database
2. Signals all connected kitchen SSE queues with the new order data
3. Each kitchen screen receives the event and renders the new order card instantly

No WebSockets, no Redis, no Celery — just Django's `StreamingHttpResponse` and Python's built-in `queue.Queue`.

---

## Data Models

```
Category
  id          Auto primary key
  name_en     Item category name in English  (e.g. "Mo:Mo")
  name_np     Item category name in Nepali
  sort_order  Integer — controls display order on the menu

MenuItem
  id          Auto primary key
  category    ForeignKey → Category
  name_en     Item name in English  (e.g. "Chicken Steam")
  name_np     Item name in Nepali
  price       Integer — price in NPR
  is_available  Boolean — if False, item is hidden from customer menu

Table
  id          Auto primary key
  number      Integer — the table number shown on the QR code

Order
  id          Auto primary key
  table       ForeignKey → Table
  status      Choice: PENDING | IN_PROGRESS | COMPLETED
  created_at  DateTime — when the order was placed
  updated_at  DateTime — last status change

OrderItem
  id          Auto primary key
  order       ForeignKey → Order
  menu_item   ForeignKey → MenuItem
  quantity    Integer
  unit_price  Integer — price snapshot at time of order (so price changes don't affect old orders)
```

---

## Project Structure

```
h:\canteen\
│
├── canteen/                  Django project package
│   ├── settings.py           Database, i18n, middleware, static files config
│   ├── urls.py               Root URL configuration
│   └── wsgi.py               WSGI entry point
│
├── menu/                     Main Django app
│   ├── models.py             All five data models
│   ├── views.py              Customer menu, order placement, kitchen SSE, QR codes
│   ├── urls.py               App-level URL patterns
│   ├── admin.py              Django admin registrations and customisations
│   ├── management/
│   │   └── commands/
│   │       └── seed_menu.py  One-time command to populate menu from MENU.md data
│   ├── templates/
│   │   ├── menu/
│   │   │   ├── order.html        Customer menu and cart page
│   │   │   └── confirmed.html    Order confirmation page
│   │   └── kitchen/
│   │       └── display.html      Kitchen order board
│   └── static/
│       ├── css/
│       │   └── style.css         Mobile-friendly styles
│       └── js/
│           ├── cart.js           Quantity controls and running total (vanilla JS)
│           └── kitchen.js        SSE EventSource listener and order card renderer
│
├── locale/
│   ├── en/LC_MESSAGES/django.po  English UI strings
│   └── ne/LC_MESSAGES/django.po  Nepali UI strings
│
├── MENU.md                   Original menu — source of truth for the seed command
├── README.md                 This file
├── manage.py
├── requirements.txt
└── .env                      CAFE_HOST, SECRET_KEY, DEBUG
```

---

## Pages and URLs

| URL | View | Who accesses it |
|---|---|---|
| `/menu/<table>/` | Customer menu page | Customers (via QR code) |
| `/order/place/` | POST — creates an order | Called by the menu form |
| `/order/confirmed/<id>/` | Order confirmation screen | Customer after placing order |
| `/order/<id>/status/` | POST — update order status | Kitchen staff buttons |
| `/kitchen/` | Kitchen display board | Kitchen staff |
| `/kitchen/stream/` | SSE stream endpoint | Kitchen page (auto-connects) |
| `/staff/qrcodes/` | Printable QR code page | Manager (login required) |
| `/admin/` | Django built-in admin | Café owner / manager |
| `/i18n/setlang/` | Django language switch | Language toggle button |

---

## Task Breakdown

### Task 1 — Django Project Setup and Data Models
Set up the Django project (`canteen`) and app (`menu`). Define all five models in `models.py`. Configure SQLite. Run `makemigrations` and `migrate`.

**Done when:** `python manage.py check` passes, `migrate` completes, all five tables exist in the database.

---

### Task 2 — Django Admin Registration and Menu Seed
Register all models with Django admin with useful list displays, filters, and inline order items. Write the `seed_menu` management command that inserts all 11 categories, ~40 menu items (with Nepali names), and 9 default tables from the existing MENU.md data.

**Done when:** Running `python manage.py seed_menu` and opening `/admin/` shows the full menu with categories, items, prices, and Nepali names.

---

### Task 3 — Customer Menu Page
Build the `/menu/<table_number>/` view and `order.html` template. Renders all available items grouped by category. Each item has +/− quantity controls. `cart.js` tracks quantities and updates the running total live. Table number is embedded in a hidden field.

**Done when:** `/menu/1/` shows the correct table number and all available items. Unavailable items are hidden. Quantity controls and total work correctly.

---

### Task 4 — Language Toggle (English / Nepali)
Enable `LocaleMiddleware` in Django settings. Create `locale/en/` and `locale/ne/` translation files. UI strings use `{% trans %}` tags. Menu item names display `name_en` or `name_np` based on the active language. A toggle button uses Django's built-in `set_language` view and stores the choice in a cookie.

**Done when:** Toggling to Nepali switches all UI labels and item names. The preference persists on page reload.

---

### Task 5 — Order Submission
The menu form POSTs to `/order/place/` with table number and a JSON-encoded cart (built by `cart.js`). The view validates data, creates the `Order` (PENDING) and each `OrderItem` with a snapshotted `unit_price`, then fires an SSE event. Redirects to the confirmation page.

**Done when:** Placing an order creates correct records in the database with PENDING status. The confirmation page shows the right items and total.

---

### Task 6 — Kitchen Display with Real-Time SSE
Build `/kitchen/` and `display.html`. On load, renders all PENDING and IN_PROGRESS orders. `kitchen.js` opens an `EventSource` to `/kitchen/stream/`. When a new order is placed, the SSE view pushes JSON to all connected kitchen clients and `kitchen.js` renders the new card without a page refresh. "Start" and "Complete" buttons POST to `/order/<id>/status/`.

**Done when:** A new order placed on the customer page appears on the kitchen screen within 1 second. Status buttons move orders through the workflow correctly.

---

### Task 7 — QR Code Generation Page
Add `/staff/qrcodes/` (login-required view). Iterates all `Table` records, generates a QR image for each using the `qrcode` Python package pointing to `http://<CAFE_HOST>:8000/menu/<number>/`. Renders a print-friendly HTML page with labeled QR codes. `CAFE_HOST` is read from `.env`.

**Done when:** Setting `CAFE_HOST=192.168.1.10` and visiting `/staff/qrcodes/` shows one correct QR code per table. Scanning with a phone opens the right menu page.

---

### Task 8 — Styling, Polish, and Deployment
Finalize mobile-friendly CSS for the customer menu (readable cards, large tap targets, sticky total bar). Complete all Nepali translations. Set `DEBUG=False`, configure `ALLOWED_HOSTS`. Run `collectstatic`. Document deployment using Waitress (`waitress-serve`) for a stable local server that keeps running after the terminal is closed.

**Done when:** Full end-to-end flow works on a real phone over Wi-Fi. Server runs stably via Waitress.

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Backend framework | Django 4.x | Batteries included, great built-in admin, ORM, i18n |
| Database | SQLite | Zero config, single file, sufficient for a café |
| Real-time | Server-Sent Events (SSE) | No Redis or WebSocket server needed; browser-native `EventSource` |
| Frontend | Django Templates + Vanilla JS | No build step, single process, works on any browser |
| i18n | Django's built-in i18n | Handles EN/NP with `.po` files and `{% trans %}` tags |
| Styling | Custom CSS (Pico CSS or plain) | Lightweight, mobile-friendly, no npm required |
| QR codes | `qrcode` Python package | Simple, generates PNG images in one call |
| Production server | Waitress | Pure-Python WSGI server, runs on Windows without extra config |
| Environment config | `python-dotenv` | Loads `CAFE_HOST`, `SECRET_KEY`, `DEBUG` from `.env` |

---

## Setup and Installation

### Prerequisites
- Python 3.10 or later
- pip

### Steps

```bash
# 1. Clone or copy the project to your machine
cd h:\canteen

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows PowerShell

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the .env file (copy and edit)
# Set your machine's LAN IP address as CAFE_HOST
# Example contents of .env:
#   SECRET_KEY=your-secret-key-here
#   DEBUG=True
#   CAFE_HOST=192.168.1.10

# 5. Apply database migrations
python manage.py migrate

# 6. Seed the menu from MENU.md data
python manage.py seed_menu

# 7. Create a Django admin superuser (for the admin panel)
python manage.py createsuperuser

# 8. Run the development server
python manage.py runserver 0.0.0.0:8000
```

The app is now accessible at `http://localhost:8000` on the server machine, and at `http://192.168.1.10:8000` (replace with your LAN IP) from any device on the same Wi-Fi network.

---

## Deployment on Local Network

For a stable server that keeps running after you close the terminal, use **Waitress**:

```bash
# Install Waitress (already in requirements.txt)
pip install waitress

# Run the server (replace IP with your machine's LAN IP)
waitress-serve --host=0.0.0.0 --port=8000 canteen.wsgi:application
```

To find your machine's LAN IP on Windows:
```powershell
ipconfig
# Look for "IPv4 Address" under your Wi-Fi adapter, e.g. 192.168.1.10
```

Set that IP as `CAFE_HOST` in your `.env` file before generating QR codes.

> **Note:** All devices (customer phones, kitchen screen, admin browser) must be connected to the same Wi-Fi network as the machine running the server.

---

## QR Code Generation

1. Log in to the staff QR page at `http://<CAFE_HOST>:8000/staff/qrcodes/`
2. A printable page opens with one QR code per table, each labeled with the table number
3. Each QR code encodes the full URL: `http://<CAFE_HOST>:8000/menu/<table_number>/`
4. Print the page, cut out the codes, laminate them, and place one on each table

To change the number of tables, go to `/admin/` → Tables → add or remove table records. Then regenerate and reprint the QR codes for the new tables.

---

## Language Support

The customer menu and ordering pages support **English** and **Nepali**.

- A language toggle button is visible on the menu page
- Tapping it switches all UI labels (category names, buttons, status messages) to Nepali
- Menu item names are stored separately as `name_en` and `name_np` in the database — no translation lookup needed for item names
- The language choice is saved in a cookie and persists for the rest of the session
- The kitchen display and admin panel are English only

To add or update translations, edit the `.po` files in `locale/ne/LC_MESSAGES/django.po` and run:
```bash
python manage.py compilemessages
```

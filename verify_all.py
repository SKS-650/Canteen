import os, django, sys, json
os.environ["DJANGO_SETTINGS_MODULE"] = "canteen.settings"
sys.path.insert(0, r"h:\canteen")
os.chdir(r"h:\canteen")
django.setup()

from django.test import Client
from menu.models import Category, MenuItem, Table, Order, OrderItem
from django.contrib.auth.models import User

errors = []
def chk(label, cond):
    s = "PASS" if cond else "FAIL"
    print(f"  {s}: {label}")
    if not cond:
        errors.append(label)

c = Client()

# TASK 1
print("\n=== TASK 1: Models & DB ===")
chk("11 categories", Category.objects.count() == 11)
chk("42 menu items", MenuItem.objects.count() == 42)
chk("9 tables", Table.objects.count() == 9)
o = Order.objects.create(table=Table.objects.first(), status=Order.PENDING)
mi = MenuItem.objects.first()
oi = OrderItem.objects.create(order=o, menu_item=mi, quantity=3, unit_price=mi.price)
chk("subtotal()", oi.subtotal() == mi.price * 3)
chk("Order.total()", o.total() == mi.price * 3)
o.delete()
chk("PENDING constant", Order.PENDING == "PENDING")
chk("IN_PROGRESS constant", Order.IN_PROGRESS == "IN_PROGRESS")
chk("COMPLETED constant", Order.COMPLETED == "COMPLETED")

# TASK 2
print("\n=== TASK 2: Admin & Seed ===")
from django.contrib.admin.sites import site
for m in ["Category", "MenuItem", "Table", "Order", "OrderItem"]:
    chk(f"{m} in admin", m in [x.__name__ for x in site._registry])
price_checks = [
    ("Chicken Steam", 120), ("Chicken Jhol", 140), ("Veg Steam", 95),
    ("Chicken Chowmein", 120), ("Chicken Biryani", 160), ("Veg Biryani", 120),
    ("Black Tea", 15), ("Milk Tea", 25), ("Black Coffee", 40),
    ("Mutton Khana", 350), ("Chana", 30), ("Waiwai Sadheko", 60),
    ("Puri Tarkari", 90), ("Veg Pasta", 100), ("Chicken Burger", 120),
]
for name, price in price_checks:
    chk(f"{name}=NPR{price}", MenuItem.objects.get(name_en=name).price == price)
bt = MenuItem.objects.get(name_en="Black Tea")
chk("Black Tea name_np set", len(bt.name_np) > 0)
cs = MenuItem.objects.get(name_en="Chicken Steam")
chk("Chicken Steam name_np set", len(cs.name_np) > 0)
chk("11 categories seeded", Category.objects.filter(sort_order__gte=1).count() == 11)
chk("Table 1-9 all exist", all(Table.objects.filter(number=n).exists() for n in range(1, 10)))

# TASK 3
print("\n=== TASK 3: Customer Menu Page ===")
r = c.get("/menu/5/")
chk("GET /menu/5/ = 200", r.status_code == 200)
html = r.content.decode("utf-8")
chk("Table 5 shown", "Table 5" in html)
chk("data-item-id", "data-item-id=" in html)
chk("data-price", "data-price=" in html)
chk("btn-minus", "btn-minus" in html)
chk("btn-plus", "btn-plus" in html)
chk("cart-data hidden field", 'id="cart-data"' in html)
chk("table_number hidden field", 'name="table_number"' in html)
chk("/order/place/ action", "/order/place/" in html)
chk("cart.js loaded", "cart.js" in html)
chk("style.css loaded", "style.css" in html)
chk("NPR prices shown", "NPR" in html)
chk("category-title divs", "category-title" in html)
# Unavailable item hidden
avail = MenuItem.objects.filter(is_available=True).first()
avail.is_available = False
avail.save()
r2 = c.get("/menu/1/")
chk("unavailable item hidden", avail.name_en not in r2.content.decode("utf-8"))
avail.is_available = True
avail.save()
chk("bad table = 404", c.get("/menu/999/").status_code == 404)

# TASK 4
print("\n=== TASK 4: Language Toggle (EN/NE) ===")
cn = Client()
r_set = cn.post("/i18n/setlang/", {"language": "ne", "next": "/menu/1/"})
chk("setlang -> 302", r_set.status_code == 302)
ne = cn.get("/menu/1/").content.decode("utf-8")
chk("lang=ne in html", 'lang="ne"' in ne)
chk("Nepali: menu word present", "\u092e\u0947\u0928\u0941" in ne)
chk("Nepali: table word present", "\u091f\u0947\u092c\u0932" in ne)
chk("Nepali: MoMo category", "\u092e:\u092e" in ne)
chk("English toggle button", ">English<" in ne)
chk("i18n form action present", "/i18n/setlang/" in ne)
cn.post("/i18n/setlang/", {"language": "en", "next": "/menu/1/"})
en = cn.get("/menu/1/").content.decode("utf-8")
chk("back to English: Place Order", "Place Order" in en)
chk("back to English: lang=en", 'lang="en"' in en)

# TASK 5
print("\n=== TASK 5: Order Submission ===")
item = MenuItem.objects.get(name_en="Chicken Jhol")
r = c.post("/order/place/", {"table_number": "4", "cart": json.dumps({str(item.id): 2})})
chk("POST /order/place/ -> 302", r.status_code == 302)
loc = r["Location"]
chk("redirects to /order/confirmed/", "/order/confirmed/" in loc)
r2 = c.get(loc)
chk("confirmation page -> 200", r2.status_code == 200)
conf = r2.content.decode("utf-8")
chk("item name on confirmation", "Chicken Jhol" in conf)
chk("total on confirmation", str(item.price * 2) in conf)
chk("table number on confirmation", "4" in conf)
o = Order.objects.filter(table__number=4).order_by("-created_at").first()
chk("order created", o is not None)
chk("order status PENDING", o and o.status == Order.PENDING)
chk("1 order item", o and o.order_items.count() == 1)
chk("quantity = 2", o and o.order_items.first().quantity == 2)
chk("unit_price snapshot", o and o.order_items.first().unit_price == item.price)
chk("total = price*2", o and o.total() == item.price * 2)
chk("empty cart safe redirect", c.post("/order/place/", {"table_number": "1", "cart": "{}"}).status_code == 302)
if o:
    o.delete()

# TASK 6
print("\n=== TASK 6: Kitchen Display & SSE ===")
t = Table.objects.get(number=1)
mi_k = MenuItem.objects.get(name_en="Veg Chowmein")
ok = Order.objects.create(table=t, status=Order.PENDING)
OrderItem.objects.create(order=ok, menu_item=mi_k, quantity=4, unit_price=mi_k.price)
rk = c.get("/kitchen/")
chk("kitchen -> 200", rk.status_code == 200)
kc = rk.content.decode("utf-8")
chk("kitchen-board div", "kitchen-board" in kc)
chk("kitchen.js loaded", "kitchen.js" in kc)
chk("status-dot element", "status-dot" in kc)
chk("order visible on board", f"order-{ok.id}" in kc)
chk("Table 1 on board", "Table 1" in kc)
chk("Start button (btn-start)", "btn-start" in kc)
chk("action=start in form", 'value="start"' in kc)
chk("Veg Chowmein on board", "Veg Chowmein" in kc)
rsse = c.get("/kitchen/stream/")
chk("SSE endpoint -> 200", rsse.status_code == 200)
chk("SSE Content-Type correct", "text/event-stream" in rsse.get("Content-Type", ""))
c.post(f"/order/{ok.id}/status/", {"action": "start"})
ok.refresh_from_db()
chk("start -> IN_PROGRESS", ok.status == Order.IN_PROGRESS)
rk2 = c.get("/kitchen/")
chk("Complete button shown for IN_PROGRESS", "btn-complete" in rk2.content.decode())
c.post(f"/order/{ok.id}/status/", {"action": "complete"})
ok.refresh_from_db()
chk("complete -> COMPLETED", ok.status == Order.COMPLETED)
chk("COMPLETED order off board", f"order-{ok.id}" not in c.get("/kitchen/").content.decode())
ok.delete()

# TASK 7
print("\n=== TASK 7: QR Code Generation ===")
chk("unauthenticated -> 302", c.get("/staff/qrcodes/").status_code == 302)
u, _ = User.objects.get_or_create(username="qrtestv3", defaults={"is_staff": True, "is_superuser": True})
u.set_password("p")
u.save()
ca = Client()
ca.login(username="qrtestv3", password="p")
rq = ca.get("/staff/qrcodes/")
chk("authenticated -> 200", rq.status_code == 200)
qc = rq.content.decode("utf-8")
chk("QR base64 PNG images", "data:image/png;base64," in qc)
chk("All 9 tables have QR codes", all(f"Table {n}" in qc for n in range(1, 10)))
chk("QR URLs contain /menu/", "/menu/" in qc)
chk("CAFE_HOST shown", "127.0.0.1" in qc)
chk("Print button present", "btn-print" in qc)
u.delete()

# TASK 8
print("\n=== TASK 8: CSS, JS, Translations, Deployment ===")
css = open(r"h:\canteen\menu\static\css\style.css", encoding="utf-8").read()
for cls in [".sticky-bar", ".btn-qty", ".item-card", ".kitchen-board", ".order-card",
            ".qr-grid", ".btn-order", ".confirm-wrap", ".kitchen-status-dot",
            ".site-header", ".category-title", ".qty-display", ".item-price",
            ".card-header", ".card-footer", ".card-items"]:
    chk(f"CSS has {cls}", cls in css)
chk("CSS position:fixed (sticky bar)", "position: fixed" in css)
chk("CSS @media print", "@media print" in css)
chk("CSS 44px (large tap targets)", "44px" in css)
chk("CSS 36px (qty button size)", "36px" in css)

cart_js = open(r"h:\canteen\menu\static\js\cart.js", encoding="utf-8").read()
chk("cart.js: writes cart-data", "cart-data" in cart_js)
chk("cart.js: updates total-display", "total-display" in cart_js)
chk("cart.js: controls btn-place-order", "btn-place-order" in cart_js)
chk("cart.js: reads data-item-id", "data-item-id" in cart_js)
chk("cart.js: handles +/- buttons", "btn-plus" in cart_js and "btn-minus" in cart_js)

kjs = open(r"h:\canteen\menu\static\js\kitchen.js", encoding="utf-8").read()
chk("kitchen.js: EventSource", "EventSource" in kjs)
chk("kitchen.js: new_order handler", "new_order" in kjs)
chk("kitchen.js: auto-reconnect", "setTimeout(connect" in kjs)
chk("kitchen.js: CSRF token", "getCsrfToken" in kjs)
chk("kitchen.js: buildOrderCard", "buildOrderCard" in kjs)
chk("kitchen.js: status indicator", "setStatus" in kjs)

ne_po = open(r"h:\canteen\locale\ne\LC_MESSAGES\django.po", encoding="utf-8").read()
chk("Nepali .po: menu word", "\u092e\u0947\u0928\u0941" in ne_po)
chk("Nepali .po: order word", "\u0905\u0930\u094d\u0921\u0930" in ne_po)
chk("Nepali .po: place order phrase", "\u0905\u0930\u094d\u0921\u0930 \u0917\u0930\u094d\u0928\u0941\u0939\u094b\u0938\u094d" in ne_po)
chk("django.mo (ne) exists", os.path.exists(r"h:\canteen\locale\ne\LC_MESSAGES\django.mo"))
chk("django.mo (en) exists", os.path.exists(r"h:\canteen\locale\en\LC_MESSAGES\django.mo"))
chk("staticfiles/ collected", os.path.exists(r"h:\canteen\staticfiles"))
chk("DEPLOY.md exists", os.path.exists(r"h:\canteen\DEPLOY.md"))
chk("start_server.bat exists", os.path.exists(r"h:\canteen\start_server.bat"))
deploy = open(r"h:\canteen\DEPLOY.md", encoding="utf-8").read()
chk("DEPLOY.md: waitress", "waitress" in deploy.lower())
chk("DEPLOY.md: CAFE_HOST", "CAFE_HOST" in deploy)
chk("DEPLOY.md: collectstatic", "collectstatic" in deploy)

print()
print("=" * 60)
if errors:
    print(f"FAILURES ({len(errors)}):")
    for e in errors:
        print(f"  - {e}")
else:
    print("ALL CHECKS PASSED - 0 FAILURES - ALL 8 TASKS VERIFIED")
print("=" * 60)

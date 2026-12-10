import os, sys, django
os.environ["DJANGO_SETTINGS_MODULE"] = "canteen.settings"
sys.path.insert(0, r"h:\canteen")
os.chdir(r"h:\canteen")
django.setup()

from django.test import Client
from menu.models import MenuItem, Table, Order, OrderItem
import json

c = Client()
errors = []

def chk(label, cond, detail=""):
    mark = "PASS" if cond else "FAIL"
    print(f"  {mark}: {label}" + (f"  [{detail}]" if detail else ""))
    if not cond:
        errors.append(label)

# Test every URL
print("=== ALL URLS ===")
chk("GET /          -> 302 redirect", c.get("/").status_code == 302)
chk("GET /menu/1/   -> 200", c.get("/menu/1/").status_code == 200)
chk("GET /menu/9/   -> 200", c.get("/menu/9/").status_code == 200)
chk("GET /menu/999/ -> 404", c.get("/menu/999/").status_code == 404)
chk("GET /kitchen/  -> 200", c.get("/kitchen/").status_code == 200)
chk("SSE /kitchen/stream/ -> 200", c.get("/kitchen/stream/").status_code == 200)
chk("GET /order/place/ -> 302 (redirect, no GET)", c.get("/order/place/").status_code == 302)
chk("GET /staff/qrcodes/ -> 302 (login needed)", c.get("/staff/qrcodes/").status_code == 302)
chk("GET /admin/ -> 302 (login needed)", c.get("/admin/").status_code == 302)
chk("GET /favicon.ico -> 200 or 404", c.get("/favicon.ico").status_code in (200, 301, 302, 404))

print("=== ORDER FLOW ===")
item = MenuItem.objects.get(name_en="Chicken Steam")
r = c.post("/order/place/", {"table_number": "3", "cart": json.dumps({str(item.id): 2})})
chk("POST /order/place/ -> 302", r.status_code == 302)
loc = r["Location"]
chk("redirected to /order/confirmed/", "/order/confirmed/" in loc)
r2 = c.get(loc)
chk("confirmation page -> 200", r2.status_code == 200)
html = r2.content.decode("utf-8")
chk("item name shown", "Chicken Steam" in html)
chk("total shown (240)", "240" in html)
chk("order confirmed title", "Confirmed" in html or "confirmed" in html.lower())
chk("Order More link back to table", "/menu/3/" in html)
o = Order.objects.filter(table__number=3).order_by("-id").first()
chk("DB: order PENDING", o and o.status == Order.PENDING)
chk("DB: 2 qty", o and o.order_items.first().quantity == 2)
chk("DB: price snapshot", o and o.order_items.first().unit_price == 120)
if o: o.delete()

print("=== LANGUAGE SWITCH ===")
ne_c = Client()
ne_c.post("/i18n/setlang/", {"language": "ne", "next": "/menu/1/"})
ne_html = ne_c.get("/menu/1/").content.decode("utf-8")
chk("Nepali: lang=ne", 'lang="ne"' in ne_html)
chk("Nepali: menu translated", "\u092e\u0947\u0928\u0941" in ne_html)
chk("Nepali: items in Nepali", "\u091a\u093f\u0915\u0928" in ne_html)

print("=== KITCHEN STATUS FLOW ===")
t = Table.objects.get(number=1)
mi = MenuItem.objects.get(name_en="Veg Steam")
ok = Order.objects.create(table=t, status=Order.PENDING)
OrderItem.objects.create(order=ok, menu_item=mi, quantity=1, unit_price=mi.price)
khtml = c.get("/kitchen/").content.decode()
chk("PENDING order on kitchen board", f"order-{ok.id}" in khtml)
chk("Start button shown", 'value="start"' in khtml)
c.post(f"/order/{ok.id}/status/", {"action": "start"})
ok.refresh_from_db()
chk("-> IN_PROGRESS", ok.status == "IN_PROGRESS")
khtml2 = c.get("/kitchen/").content.decode()
chk("Complete button shown", 'value="complete"' in khtml2)
c.post(f"/order/{ok.id}/status/", {"action": "complete"})
ok.refresh_from_db()
chk("-> COMPLETED", ok.status == "COMPLETED")
chk("COMPLETED off board", f"order-{ok.id}" not in c.get("/kitchen/").content.decode())
ok.delete()

print()
if errors:
    print(f"FAILURES: {errors}")
else:
    print("ALL LIVE CHECKS PASSED")

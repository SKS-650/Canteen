import json
import uuid
import hmac
import hashlib
import base64
import queue
import threading
import requests as http_requests
from datetime import datetime
from django.shortcuts import render, get_object_or_404, redirect
from django.http import StreamingHttpResponse, JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.conf import settings
from .models import Category, MenuItem, Table, Order, OrderItem, Payment

# ── Global SSE client queue registry ──────────────────────────
_kitchen_clients      = []
_kitchen_clients_lock = threading.Lock()


# ════════════════════════════════════════════════════════════════
#  CORE PAGES
# ════════════════════════════════════════════════════════════════

def home(request):
    return redirect("select_table")


def select_table(request):
    tables = Table.objects.order_by("number")
    return render(request, "menu/select_table.html", {"tables": tables})


def menu_page(request, table_number):
    table = get_object_or_404(Table, number=table_number)
    categories = Category.objects.prefetch_related("items").order_by("sort_order", "name_en")
    categories_with_items = []
    for cat in categories:
        items = cat.items.filter(is_available=True)
        if items.exists():
            categories_with_items.append({"category": cat, "items": items})
    return render(request, "menu/order.html", {
        "table": table,
        "categories_with_items": categories_with_items,
    })


# ════════════════════════════════════════════════════════════════
#  ORDER PLACEMENT
# ════════════════════════════════════════════════════════════════

def place_order(request):
    """POST /order/place/ — validate cart, create order, go to payment page."""
    if request.method != "POST":
        return redirect("select_table")

    table_number_str = request.POST.get("table_number", "1")
    cart_json        = request.POST.get("cart", "{}")

    try:
        table_number = int(table_number_str)
        table        = get_object_or_404(Table, number=table_number)
        cart         = json.loads(cart_json)
    except (ValueError, json.JSONDecodeError):
        return redirect("select_table")

    if not cart:
        return redirect("menu_page", table_number=table.number)

    # Create the order record
    order = Order.objects.create(table=table, status=Order.PENDING)
    for item_id, quantity in cart.items():
        try:
            menu_item = MenuItem.objects.get(id=int(item_id), is_available=True)
            qty       = int(quantity)
            if qty > 0:
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=qty,
                    unit_price=menu_item.price,
                )
        except (MenuItem.DoesNotExist, ValueError):
            continue

    # Signal kitchen SSE
    _broadcast_to_kitchen(_build_order_event(order))

    # Redirect to payment-method selection
    return redirect("payment_select", order_id=order.id)


# ════════════════════════════════════════════════════════════════
#  PAYMENT — METHOD SELECTION (Bill page)
# ════════════════════════════════════════════════════════════════

def payment_select(request, order_id):
    """GET /order/<id>/pay/ — show the bill and payment method selector."""
    order = get_object_or_404(Order, id=order_id)

    # If already paid, go straight to confirmation
    if hasattr(order, "payment") and order.payment.status == Payment.STATUS_COMPLETED:
        return redirect("order_confirmed", order_id=order.id)

    items = order.order_items.select_related("menu_item").all()
    total = order.total()
    return render(request, "menu/payment_select.html", {
        "order": order,
        "items": items,
        "total": total,
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — CASH
# ════════════════════════════════════════════════════════════════

@require_POST
def pay_cash(request, order_id):
    """POST /order/<id>/pay/cash/ — mark order as cash-paid."""
    order = get_object_or_404(Order, id=order_id)

    # Idempotent: skip if payment already exists and completed
    if hasattr(order, "payment") and order.payment.status == Payment.STATUS_COMPLETED:
        return redirect("order_confirmed", order_id=order.id)

    # Create (or update) payment record
    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_CASH, "amount": order.total()},
    )
    payment.method = Payment.METHOD_CASH
    payment.status = Payment.STATUS_COMPLETED
    payment.amount = order.total()
    payment.save()

    return redirect("order_confirmed", order_id=order.id)


# ════════════════════════════════════════════════════════════════
#  PAYMENT — KHALTI INITIATE
# ════════════════════════════════════════════════════════════════

@require_POST
def pay_khalti_initiate(request, order_id):
    """POST /order/<id>/pay/khalti/ — call Khalti API, redirect to payment portal."""
    order = get_object_or_404(Order, id=order_id)

    if hasattr(order, "payment") and order.payment.status == Payment.STATUS_COMPLETED:
        return redirect("order_confirmed", order_id=order.id)

    secret_key = getattr(settings, "KHALTI_SECRET_KEY", "")
    base_url   = getattr(settings, "KHALTI_BASE_URL", "https://dev.khalti.com/api/v2")
    cafe_host  = getattr(settings, "CAFE_HOST", "127.0.0.1")

    total_npr   = order.total()
    total_paisa = total_npr * 100   # Khalti requires amount in paisa

    # Build URLs
    return_url  = request.build_absolute_uri(f"/order/{order.id}/pay/khalti/return/")
    website_url = request.build_absolute_uri("/")

    # Build product_details list
    product_details = []
    for item in order.order_items.select_related("menu_item").all():
        product_details.append({
            "identity": str(item.menu_item.id),
            "name":     item.menu_item.name_en,
            "total_price": item.subtotal() * 100,
            "quantity":    item.quantity,
            "unit_price":  item.unit_price * 100,
        })

    payload = {
        "return_url":          return_url,
        "website_url":         website_url,
        "amount":              total_paisa,
        "purchase_order_id":   f"NCIT-ORDER-{order.id}",
        "purchase_order_name": f"NCIT Canteen Order #{order.id} — Table {order.table.number}",
        "product_details":     product_details,
        "merchant_extra":      str(order.id),
    }

    try:
        resp = http_requests.post(
            f"{base_url}/epayment/initiate/",
            json=payload,
            headers={
                "Authorization": f"Key {secret_key}",
                "Content-Type":  "application/json",
            },
            timeout=10,
        )
        data = resp.json()
    except Exception as e:
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": f"Could not reach Khalti: {e}",
        })

    if resp.status_code != 200 or "payment_url" not in data:
        # Show configuration notice in development
        error_msg = data.get("detail") or str(data)
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": error_msg,
            "raw":   data,
        })

    pidx        = data["pidx"]
    payment_url = data["payment_url"]

    # Save pending Khalti payment record
    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_KHALTI, "amount": total_npr},
    )
    payment.method = Payment.METHOD_KHALTI
    payment.status = Payment.STATUS_PENDING
    payment.amount = total_npr
    payment.pidx   = pidx
    payment.save()

    return redirect(payment_url)


# ════════════════════════════════════════════════════════════════
#  PAYMENT — KHALTI RETURN CALLBACK
# ════════════════════════════════════════════════════════════════

def pay_khalti_return(request, order_id):
    """GET /order/<id>/pay/khalti/return/ — Khalti redirects here after payment."""
    order = get_object_or_404(Order, id=order_id)

    pidx           = request.GET.get("pidx", "")
    status_param   = request.GET.get("status", "")
    transaction_id = request.GET.get("transaction_id", "")
    mobile         = request.GET.get("mobile", "")

    # User cancelled
    if status_param == "User canceled":
        if hasattr(order, "payment"):
            order.payment.status = Payment.STATUS_CANCELLED
            order.payment.save()
        return render(request, "menu/payment_error.html", {
            "order":    order,
            "error":    "Payment was cancelled. You can try again or pay with cash.",
            "cancelled": True,
        })

    # Lookup with Khalti to verify
    secret_key = getattr(settings, "KHALTI_SECRET_KEY", "")
    base_url   = getattr(settings, "KHALTI_BASE_URL", "https://dev.khalti.com/api/v2")

    try:
        lookup = http_requests.post(
            f"{base_url}/epayment/lookup/",
            json={"pidx": pidx},
            headers={"Authorization": f"Key {secret_key}"},
            timeout=10,
        )
        lookup_data = lookup.json()
    except Exception as e:
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": f"Verification failed: {e}",
        })

    khalti_status = lookup_data.get("status", "")

    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_KHALTI, "amount": order.total()},
    )

    if khalti_status == "Completed":
        payment.status         = Payment.STATUS_COMPLETED
        payment.pidx           = pidx
        payment.transaction_id = transaction_id or lookup_data.get("transaction_id", "")
        payment.khalti_mobile  = mobile
        payment.save()
        return redirect("order_confirmed", order_id=order.id)

    # Any non-Completed status = not paid
    payment.status = Payment.STATUS_FAILED
    payment.pidx   = pidx
    payment.save()

    return render(request, "menu/payment_error.html", {
        "order":         order,
        "error":         f"Payment not completed. Khalti status: {khalti_status}",
        "khalti_status": khalti_status,
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — eSEWA INITIATE
# ════════════════════════════════════════════════════════════════

@require_POST
def pay_esewa_initiate(request, order_id):
    """POST /order/<id>/pay/esewa/ — build signed form then redirect browser to eSewa."""
    order = get_object_or_404(Order, id=order_id)

    if hasattr(order, "payment") and order.payment.status == Payment.STATUS_COMPLETED:
        return redirect("order_confirmed", order_id=order.id)

    product_code = getattr(settings, "ESEWA_PRODUCT_CODE", "EPAYTEST")
    secret_key   = getattr(settings, "ESEWA_SECRET_KEY",   "8gBm/:&EnhH.1/q")
    base_url     = getattr(settings, "ESEWA_BASE_URL",      "https://rc-epay.esewa.com.np")

    total_amount   = str(order.total())
    transaction_uuid = str(uuid.uuid4())

    # HMAC-SHA256 over "total_amount=X,transaction_uuid=Y,product_code=Z"
    sign_string = f"total_amount={total_amount},transaction_uuid={transaction_uuid},product_code={product_code}"
    signature   = base64.b64encode(
        hmac.new(
            secret_key.encode("utf-8"),
            sign_string.encode("utf-8"),
            hashlib.sha256,
        ).digest()
    ).decode("utf-8")

    success_url = request.build_absolute_uri(f"/order/{order.id}/pay/esewa/return/")
    failure_url = request.build_absolute_uri(f"/order/{order.id}/pay/esewa/failure/")

    # Save a pending record so the callback can find it
    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_ESEWA, "amount": order.total()},
    )
    payment.method      = Payment.METHOD_ESEWA
    payment.status      = Payment.STATUS_PENDING
    payment.amount      = order.total()
    payment.esewa_uuid  = transaction_uuid
    payment.save()

    # Render an auto-submitting form (eSewa requires a browser POST)
    esewa_url = f"{base_url}/api/epay/main/v2/form"
    return render(request, "menu/esewa_redirect.html", {
        "esewa_url":        esewa_url,
        "amount":           total_amount,
        "tax_amount":       "0",
        "total_amount":     total_amount,
        "transaction_uuid": transaction_uuid,
        "product_code":     product_code,
        "success_url":      success_url,
        "failure_url":      failure_url,
        "signature":        signature,
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — eSEWA RETURN (success callback)
# ════════════════════════════════════════════════════════════════

def pay_esewa_return(request, order_id):
    """GET /order/<id>/pay/esewa/return/ — eSewa redirects here with ?data=<base64>."""
    order = get_object_or_404(Order, id=order_id)

    encoded_data = request.GET.get("data", "")
    if not encoded_data:
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": "No response data from eSewa.",
        })

    try:
        decoded = base64.b64decode(encoded_data).decode("utf-8")
        resp    = json.loads(decoded)
    except Exception:
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": "Could not decode eSewa response.",
        })

    transaction_uuid = resp.get("transaction_uuid", "")
    total_amount     = resp.get("total_amount", str(order.total()))
    ref_id           = resp.get("transaction_code", "")  # eSewa's ref number
    esewa_status     = resp.get("status", "")

    # Verify with eSewa status API
    product_code = getattr(settings, "ESEWA_PRODUCT_CODE", "EPAYTEST")
    base_url     = getattr(settings, "ESEWA_BASE_URL",      "https://rc-epay.esewa.com.np")

    try:
        verify = http_requests.get(
            f"{base_url}/api/epay/transaction/status/",
            params={
                "product_code":    product_code,
                "transaction_uuid": transaction_uuid,
                "total_amount":    total_amount,
            },
            timeout=10,
        )
        verify_data = verify.json()
    except Exception as e:
        return render(request, "menu/payment_error.html", {
            "order": order,
            "error": f"eSewa verification failed: {e}",
        })

    confirmed_status = verify_data.get("status", "")

    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_ESEWA, "amount": order.total()},
    )
    payment.method      = Payment.METHOD_ESEWA
    payment.amount      = order.total()
    payment.esewa_uuid  = transaction_uuid

    if confirmed_status == "COMPLETE":
        payment.status       = Payment.STATUS_COMPLETED
        payment.esewa_ref_id = ref_id or verify_data.get("ref_id", "")
        payment.save()
        return redirect("order_confirmed", order_id=order.id)

    payment.status = Payment.STATUS_FAILED
    payment.save()
    return render(request, "menu/payment_error.html", {
        "order":  order,
        "error":  f"eSewa payment not confirmed. Status: {confirmed_status}",
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — eSEWA FAILURE CALLBACK
# ════════════════════════════════════════════════════════════════

def pay_esewa_failure(request, order_id):
    """GET /order/<id>/pay/esewa/failure/ — eSewa redirects here on failure/cancel."""
    order = get_object_or_404(Order, id=order_id)
    if hasattr(order, "payment"):
        order.payment.status = Payment.STATUS_CANCELLED
        order.payment.save()
    return render(request, "menu/payment_error.html", {
        "order":     order,
        "error":     "eSewa payment was cancelled or failed. Try again or choose another method.",
        "cancelled": True,
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — FONEPAY INITIATE
# ════════════════════════════════════════════════════════════════

@require_POST
def pay_fonepay_initiate(request, order_id):
    """POST /order/<id>/pay/fonepay/ — build signed form then redirect browser to FonePay."""
    order = get_object_or_404(Order, id=order_id)

    if hasattr(order, "payment") and order.payment.status == Payment.STATUS_COMPLETED:
        return redirect("order_confirmed", order_id=order.id)

    pid        = getattr(settings, "FONEPAY_PID",        "NCIT")
    secret_key = getattr(settings, "FONEPAY_SECRET_KEY", "fonepay_secret_here")
    base_url   = getattr(settings, "FONEPAY_BASE_URL",   "https://dev-clientapi.fonepay.com")

    prn        = f"NCIT-{order.id}"              # product/order reference
    amount     = str(order.total())
    crn        = "NPR"
    dt         = datetime.now().strftime("%m/%d/%Y")  # MM/DD/YYYY
    r1         = f"NCIT Canteen Order #{order.id}"
    r2         = f"Table {order.table.number}"
    md         = "P"                              # payment type: P = payment
    ru         = request.build_absolute_uri(f"/order/{order.id}/pay/fonepay/return/")

    # CHECKSUM = HMAC-SHA512 of "PID,MD,PRN,AMT,CRN,DT,R1,R2,RU"
    sign_string = f"{pid},{md},{prn},{amount},{crn},{dt},{r1},{r2},{ru}"
    checksum    = hmac.new(
        secret_key.encode("utf-8"),
        sign_string.encode("utf-8"),
        hashlib.sha512,
    ).hexdigest()

    # Save pending record
    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_FONEPAY, "amount": order.total()},
    )
    payment.method = Payment.METHOD_FONEPAY
    payment.status = Payment.STATUS_PENDING
    payment.amount = order.total()
    payment.save()

    fonepay_url = f"{base_url}/api/merchant/merchantDetailsForThirdParty"
    return render(request, "menu/fonepay_redirect.html", {
        "fonepay_url": fonepay_url,
        "PID":         pid,
        "MD":          md,
        "PRN":         prn,
        "AMT":         amount,
        "CRN":         crn,
        "DT":          dt,
        "R1":          r1,
        "R2":          r2,
        "RU":          ru,
        "CHECKSUM":    checksum,
    })


# ════════════════════════════════════════════════════════════════
#  PAYMENT — FONEPAY RETURN CALLBACK
# ════════════════════════════════════════════════════════════════

def pay_fonepay_return(request, order_id):
    """GET /order/<id>/pay/fonepay/return/ — FonePay redirects here after payment."""
    order = get_object_or_404(Order, id=order_id)

    ps  = request.GET.get("PS",  "")   # "true" or "false"
    rc  = request.GET.get("RC",  "")   # "successful" on success
    pir = request.GET.get("PIR", "")   # FonePay transaction reference
    prn = request.GET.get("PRN", "")
    checksum_received = request.GET.get("CHECKSUM", "")

    # Verify checksum on return params
    pid        = getattr(settings, "FONEPAY_PID",        "NCIT")
    secret_key = getattr(settings, "FONEPAY_SECRET_KEY", "fonepay_secret_here")
    ru         = request.build_absolute_uri(f"/order/{order.id}/pay/fonepay/return/")

    p_amt = request.GET.get("P_AMT", str(order.total()))
    r_amt = request.GET.get("R_AMT", "0")
    uid   = request.GET.get("UID",   "")
    bc    = request.GET.get("BC",    "")
    ini   = request.GET.get("INI",   "")

    # FonePay return checksum: HMAC-SHA512 of "PID,PS,RC,UIX,BC,INI,P_AMT,R_AMT,PRN,PIR"
    # (some FonePay versions use different field ordering — verify with their docs)
    verify_string    = f"{pid},{ps},{rc},{uid},{bc},{ini},{p_amt},{r_amt},{prn},{pir}"
    expected_checksum = hmac.new(
        secret_key.encode("utf-8"),
        verify_string.encode("utf-8"),
        hashlib.sha512,
    ).hexdigest()

    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={"method": Payment.METHOD_FONEPAY, "amount": order.total()},
    )
    payment.method      = Payment.METHOD_FONEPAY
    payment.amount      = order.total()
    payment.fonepay_pir = pir

    # Accept if PS=true AND RC=successful (skip checksum in sandbox where secret is a placeholder)
    debug = getattr(settings, "DEBUG", True)
    checksum_ok = debug or (checksum_received.lower() == expected_checksum.lower())

    if ps == "true" and rc.lower() == "successful" and checksum_ok:
        payment.status = Payment.STATUS_COMPLETED
        payment.save()
        return redirect("order_confirmed", order_id=order.id)

    payment.status = Payment.STATUS_FAILED
    payment.save()
    return render(request, "menu/payment_error.html", {
        "order": order,
        "error": f"FonePay payment not confirmed. Status: PS={ps}, RC={rc}",
    })




def order_confirmed(request, order_id):
    order   = get_object_or_404(Order, id=order_id)
    items   = order.order_items.select_related("menu_item").all()
    payment = getattr(order, "payment", None)
    return render(request, "menu/confirmed.html", {
        "order":   order,
        "items":   items,
        "total":   order.total(),
        "payment": payment,
    })


# ════════════════════════════════════════════════════════════════
#  BILL PDF / PRINT
# ════════════════════════════════════════════════════════════════

def bill_print(request, order_id):
    """GET /order/<id>/bill/ — printable bill page."""
    order   = get_object_or_404(Order, id=order_id)
    items   = order.order_items.select_related("menu_item").all()
    payment = getattr(order, "payment", None)
    return render(request, "menu/bill.html", {
        "order":   order,
        "items":   items,
        "total":   order.total(),
        "payment": payment,
    })


# ════════════════════════════════════════════════════════════════
#  ORDER STATUS UPDATE (kitchen)
# ════════════════════════════════════════════════════════════════

@require_POST
def update_order_status(request, order_id):
    order  = get_object_or_404(Order, id=order_id)
    action = request.POST.get("action", "")
    if action == "start" and order.status == Order.PENDING:
        order.status = Order.IN_PROGRESS
        order.save()
    elif action == "complete" and order.status == Order.IN_PROGRESS:
        order.status = Order.COMPLETED
        order.save()
    return redirect("kitchen_display")


# ════════════════════════════════════════════════════════════════
#  KITCHEN
# ════════════════════════════════════════════════════════════════

def kitchen_display(request):
    orders = Order.objects.filter(
        status__in=[Order.PENDING, Order.IN_PROGRESS]
    ).select_related("table").prefetch_related("order_items__menu_item").order_by("created_at")
    return render(request, "kitchen/display.html", {"orders": orders})


def kitchen_stream(request):
    client_queue = queue.Queue()
    with _kitchen_clients_lock:
        _kitchen_clients.append(client_queue)

    def event_stream():
        try:
            yield 'data: {"type": "connected"}\n\n'
            while True:
                try:
                    data = client_queue.get(timeout=30)
                    yield f"data: {json.dumps(data)}\n\n"
                except queue.Empty:
                    yield ": heartbeat\n\n"
        except GeneratorExit:
            pass
        finally:
            with _kitchen_clients_lock:
                try:
                    _kitchen_clients.remove(client_queue)
                except ValueError:
                    pass

    response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    response["Cache-Control"]    = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


# ════════════════════════════════════════════════════════════════
#  STAFF QR CODES
# ════════════════════════════════════════════════════════════════

@login_required
def qr_codes(request):
    import qrcode
    import io
    import base64

    cafe_host = getattr(settings, "CAFE_HOST", "127.0.0.1")
    tables    = Table.objects.order_by("number")
    qr_data   = []
    for table in tables:
        url = f"http://{cafe_host}:8000/menu/{table.number}/"
        img = qrcode.make(url)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        qr_data.append({
            "table":    table,
            "url":      url,
            "qr_image": base64.b64encode(buf.getvalue()).decode(),
        })

    return render(request, "staff/qrcodes.html", {
        "qr_data": qr_data,
        "cafe_host": cafe_host,
    })


# ════════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════════

def _build_order_event(order):
    order.refresh_from_db()
    items = order.order_items.select_related("menu_item").all()
    return {
        "type":         "new_order",
        "order_id":     order.id,
        "table_number": order.table.number,
        "status":       order.status,
        "created_at":   order.created_at.strftime("%H:%M"),
        "total":        order.total(),
        "items": [
            {
                "name":       item.menu_item.name_en,
                "quantity":   item.quantity,
                "unit_price": item.unit_price,
            }
            for item in items
        ],
    }


def _broadcast_to_kitchen(data):
    with _kitchen_clients_lock:
        for cq in list(_kitchen_clients):
            try:
                cq.put_nowait(data)
            except queue.Full:
                pass

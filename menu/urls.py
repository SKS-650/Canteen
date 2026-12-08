from django.urls import path
from django.views.generic.base import RedirectView
from . import views

urlpatterns = [
    # Favicon
    path("favicon.ico", RedirectView.as_view(url="/static/favicon.ico", permanent=True)),

    # Root & table selection
    path("",                   views.home,           name="home"),
    path("select-table/",      views.select_table,   name="select_table"),

    # Customer menu
    path("menu/<int:table_number>/", views.menu_page, name="menu_page"),

    # Order placement → goes to payment selection
    path("order/place/",             views.place_order,     name="place_order"),

    # ── Payment ──────────────────────────────────────────────
    # Bill + method selector
    path("order/<int:order_id>/pay/",              views.payment_select,       name="payment_select"),
    # Cash
    path("order/<int:order_id>/pay/cash/",         views.pay_cash,             name="pay_cash"),
    # Khalti initiate
    path("order/<int:order_id>/pay/khalti/",       views.pay_khalti_initiate,  name="pay_khalti_initiate"),
    # Khalti return callback
    path("order/<int:order_id>/pay/khalti/return/",views.pay_khalti_return,    name="pay_khalti_return"),
    # eSewa initiate
    path("order/<int:order_id>/pay/esewa/",         views.pay_esewa_initiate,  name="pay_esewa_initiate"),
    # eSewa success callback
    path("order/<int:order_id>/pay/esewa/return/",  views.pay_esewa_return,    name="pay_esewa_return"),
    # eSewa failure/cancel callback
    path("order/<int:order_id>/pay/esewa/failure/", views.pay_esewa_failure,   name="pay_esewa_failure"),
    # FonePay initiate
    path("order/<int:order_id>/pay/fonepay/",         views.pay_fonepay_initiate, name="pay_fonepay_initiate"),
    # FonePay return callback
    path("order/<int:order_id>/pay/fonepay/return/",  views.pay_fonepay_return,   name="pay_fonepay_return"),

    # Confirmation & bill
    path("order/confirmed/<int:order_id>/",        views.order_confirmed,      name="order_confirmed"),
    path("order/<int:order_id>/bill/",             views.bill_print,           name="bill_print"),

    # Order status update (kitchen)
    path("order/<int:order_id>/status/", views.update_order_status, name="update_order_status"),

    # Kitchen display
    path("kitchen/",        views.kitchen_display, name="kitchen_display"),
    path("kitchen/stream/", views.kitchen_stream,  name="kitchen_stream"),

    # Staff QR codes
    path("staff/qrcodes/",  views.qr_codes,        name="qr_codes"),
]

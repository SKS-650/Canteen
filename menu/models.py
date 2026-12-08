from django.db import models
from django.utils.translation import gettext_lazy as _
import uuid


class Category(models.Model):
    name_en = models.CharField(max_length=100)
    name_np = models.CharField(max_length=100)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name_en"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name_en


class MenuItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="items")
    name_en = models.CharField(max_length=100)
    name_np = models.CharField(max_length=100)
    price = models.IntegerField()
    is_available = models.BooleanField(default=True)
    image = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["name_en"]

    def __str__(self):
        return f"{self.name_en} (NPR {self.price})"

    def image_url(self):
        if self.image:
            return f"/static/images/menu/{self.image}"
        return "/static/images/menu/default.jpg"


class Table(models.Model):
    number = models.IntegerField(unique=True)

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"Table {self.number}"


class Order(models.Model):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    STATUS_CHOICES = [
        (PENDING, _("Pending")),
        (IN_PROGRESS, _("In Progress")),
        (COMPLETED, _("Completed")),
    ]

    table = models.ForeignKey(Table, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.id} - Table {self.table.number} - {self.status}"

    def total(self):
        return sum(item.quantity * item.unit_price for item in self.order_items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="order_items")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.IntegerField()
    unit_price = models.IntegerField()

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name_en}"

    def subtotal(self):
        return self.quantity * self.unit_price


class Payment(models.Model):
    """Tracks payment attempts for an order."""

    METHOD_CASH    = "CASH"
    METHOD_KHALTI  = "KHALTI"
    METHOD_ESEWA   = "ESEWA"
    METHOD_FONEPAY = "FONEPAY"
    METHOD_CHOICES = [
        (METHOD_CASH,    _("Cash")),
        (METHOD_KHALTI,  _("Khalti")),
        (METHOD_ESEWA,   _("eSewa")),
        (METHOD_FONEPAY, _("FonePay")),
    ]

    STATUS_PENDING   = "PENDING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED    = "FAILED"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (STATUS_PENDING,   _("Pending")),
        (STATUS_COMPLETED, _("Completed")),
        (STATUS_FAILED,    _("Failed")),
        (STATUS_CANCELLED, _("Cancelled")),
    ]

    order          = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    method         = models.CharField(max_length=10, choices=METHOD_CHOICES)
    status         = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PENDING)
    amount         = models.IntegerField()          # NPR (not paisa)

    # Khalti-specific fields
    pidx           = models.CharField(max_length=100, blank=True, default="")
    transaction_id = models.CharField(max_length=100, blank=True, default="")
    khalti_mobile  = models.CharField(max_length=20,  blank=True, default="")

    # eSewa-specific fields
    esewa_ref_id      = models.CharField(max_length=100, blank=True, default="")
    esewa_uuid        = models.CharField(max_length=100, blank=True, default="")

    # FonePay-specific fields
    fonepay_pir       = models.CharField(max_length=100, blank=True, default="")  # FonePay ref

    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment #{self.id} — Order #{self.order_id} — {self.method} — {self.status}"

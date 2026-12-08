from django.contrib import admin
from .models import Category, MenuItem, Table, Order, OrderItem, Payment


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_np', 'sort_order')
    ordering = ('sort_order', 'name_en')
    search_fields = ('name_en', 'name_np')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_np', 'category', 'price', 'is_available')
    list_filter = ('category', 'is_available')
    search_fields = ('name_en', 'name_np')
    list_editable = ('price', 'is_available')
    ordering = ('category__sort_order', 'name_en')


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('number',)
    ordering = ('number',)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('menu_item', 'quantity', 'unit_price', 'subtotal_display')
    fields = ('menu_item', 'quantity', 'unit_price', 'subtotal_display')

    def subtotal_display(self, obj):
        return f"NPR {obj.subtotal()}"
    subtotal_display.short_description = 'Subtotal'


class PaymentInline(admin.StackedInline):
    model = Payment
    extra = 0
    readonly_fields = ('method', 'status', 'amount', 'pidx', 'transaction_id',
                       'khalti_mobile', 'created_at', 'updated_at')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'table', 'status', 'payment_method_display',
                    'payment_status_display', 'created_at', 'total_display')
    list_filter = ('status', 'table', 'payment__method', 'payment__status')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [OrderItemInline, PaymentInline]
    ordering = ('-created_at',)

    def total_display(self, obj):
        return f"NPR {obj.total()}"
    total_display.short_description = 'Total'

    def payment_method_display(self, obj):
        p = getattr(obj, 'payment', None)
        return p.get_method_display() if p else '—'
    payment_method_display.short_description = 'Pay Method'

    def payment_status_display(self, obj):
        p = getattr(obj, 'payment', None)
        return p.get_status_display() if p else '—'
    payment_status_display.short_description = 'Pay Status'


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity', 'unit_price')
    list_filter = ('order__status',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'method', 'status', 'amount',
                    'transaction_id', 'created_at')
    list_filter = ('method', 'status')
    readonly_fields = ('created_at', 'updated_at')
    search_fields = ('transaction_id', 'pidx', 'order__id')
    ordering = ('-created_at',)

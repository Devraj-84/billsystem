from django.contrib import admin #type: ignore
from .models import Category, Product, Customer, Bill, BillItem


# --- Product Admin ---
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'sku',
        'price',
        'gst_percent',
        'price_inc_gst_display', # Custom method to display calculated price
        'stock'
    )
    search_fields = ('name', 'sku')
    list_filter = ('category', 'gst_percent')

    # Custom method to call the model's calculated price method
    def price_inc_gst_display(self, obj):
        # Use a formatter for currency display
        return f"₹ {obj.price_including_gst():.2f}"
    price_inc_gst_display.short_description = 'Price (Inc. GST)'
    price_inc_gst_display.admin_order_field = 'price'


# --- Bill Item Inline ---
# Inline is essential for adding/editing BillItems directly when viewing a Bill
class BillItemInline(admin.TabularInline):
    model = BillItem
    extra = 0
    # Make sure price and GST are displayed, but not easily changed for historical integrity
    readonly_fields = ('unit_price', 'gst_percent') 
    # Optional: You could add fields to display the calculated line totals here too


# --- Bill Admin ---
@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    inlines = [BillItemInline]
    list_display = (
        'invoice_number',
        'customer',
        'date',
        'total_amount',
        'total_gst',
        'total_payable',  # Custom method to display the sum
    )
    # The fields below should not be manually editable; they must be calculated.
    readonly_fields = ('total_amount', 'total_gst', 'invoice_number') 
    search_fields = ('invoice_number', 'customer__name')
    list_filter = ('date',)

    # Custom method to calculate and display the final payable amount
    def total_payable(self, obj):
        return obj.total_amount + obj.total_gst
    total_payable.short_description = 'Total Payable'


# --- Simple Registrations (No Custom Admin Classes needed) ---
admin.site.register(Category)
admin.site.register(Customer) 
# Product and Bill are registered using the @admin.register decorator
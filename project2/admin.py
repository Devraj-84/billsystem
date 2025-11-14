from django.contrib import admin 
from .models import Category, Product, Customer, Bill, BillItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'product_code_display',  
        'price',
        'gst_percent',
        'price_inc_gst_display',
        'stock'
    )
    search_fields = ('name', 'product_code')
    list_filter = ('category', 'gst_percent')

    def product_code_display(self, obj):
        return obj.product_code
    
    product_code_display.short_description = 'Product Code' 
    

    def price_inc_gst_display(self, obj):

        return f"₹ {obj.price_including_gst():.2f}"
    price_inc_gst_display.short_description = 'Price (Inc. GST)'
    price_inc_gst_display.admin_order_field = 'price'

    def price_inc_gst_display(self, obj):

        return f"₹ {obj.price_including_gst():.2f}"
    price_inc_gst_display.short_description = 'Price (Inc. GST)'
    price_inc_gst_display.admin_order_field = 'price'


class BillItemInline(admin.TabularInline):
    model = BillItem
    extra = 0
    readonly_fields = ('unit_price', 'gst_percent') 


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    inlines = [BillItemInline]
    list_display = (
        'invoice_number',
        'customer',
        'date',
        'total_amount',
        'total_gst',
        'total_payable',  
    )
    
    readonly_fields = ('total_amount', 'total_gst', 'invoice_number') 
    search_fields = ('invoice_number', 'customer__name')
    list_filter = ('date',)

    def total_payable(self, obj):
        return obj.total_amount + obj.total_gst
    total_payable.short_description = 'Total Payable'


admin.site.register(Category)
admin.site.register(Customer) 

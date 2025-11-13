from django.db import models
from django.utils import timezone
from django.db.models import Sum, F # <-- ADDED for calculating totals

# --- Core Inventory Models ---

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2) # price per piece (without GST)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=18.00)
    stock = models.IntegerField(default=0)

    def gst_amount(self):
        # Ensure Decimal calculation for precision
        return (self.price * self.gst_percent) / 100

    def price_including_gst(self):
        return self.price + self.gst_amount()

    def __str__(self):
        return f"{self.name} ({self.sku})"

# --- Customer Model ---

class Customer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name

# --- Billing Models ---

class Bill(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateTimeField(default=timezone.now)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_gst = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # Changed unique=True field to allow blank, as it's generated on save.
    invoice_number = models.CharField(max_length=50, unique=True, blank=True) 

    def calculate_totals(self):
        """Aggregates totals from all related BillItems."""
        return self.items.aggregate(
            total_amount_sum=Sum(F('unit_price') * F('quantity')),
            total_gst_sum=Sum((F('unit_price') * F('quantity')) * (F('gst_percent') / 100))
        )

    def save(self, *args, **kwargs):
        # 1. Generate Invoice Number only on creation
        if not self.invoice_number:
            # Simple sequencing logic (robust methods use transaction management)
            last_bill = Bill.objects.all().order_by('-id').first()
            last_id = (last_bill.id if last_bill else 0) + 1
            self.invoice_number = f"INV-{last_id:05d}"
        
        # NOTE: Total calculation is best handled by signals (post_save/post_delete
        # on BillItem) or by the view/admin save logic itself, as calculating here 
        # doesn't account for BillItems added immediately after Bill creation.
        # However, to demonstrate, here's the calculation if called externally:
        # totals = self.calculate_totals()
        # self.total_amount = totals['total_amount_sum'] or 0
        # self.total_gst = totals['total_gst_sum'] or 0

        super().save(*args, **kwargs)

    def __str__(self):
        return f"INV-{self.invoice_number}"

class BillItem(models.Model):
    bill = models.ForeignKey(Bill, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2) # snapshot of product.price
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2)


    def line_total(self):
        return self.unit_price * self.quantity

    def line_gst(self):
        return (self.line_total() * self.gst_percent) / 100

    def line_total_with_gst(self):
        return self.line_total() + self.line_gst()
        
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
from django.db import models
from django.utils import timezone
from django.db.models import Sum, F 

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.CharField(max_length=50, blank=True, null=True)  # e.g., "Electronics"
    name = models.CharField(max_length=200)
    product_code = models.CharField(max_length=50, unique=True, blank=True, null=True, help_text="A simple code for this product (e.g., PROD-001). Leave blank to auto-generate.")  # Client-friendly SKU
    price = models.DecimalField(max_digits=10, decimal_places=2)  # price per piece (without GST)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=18.00)
    stock = models.IntegerField(default=0)

    def save(self, *args, **kwargs):
        if not self.product_code:
            base = self.name.upper().replace(' ', '-')[:10]  # E.g., "Laptop Bag" -> "LAPTOP-BAG"
            last_product = Product.objects.all().order_by('-id').first()
            next_id = (last_product.id if last_product else 0) + 1
            self.product_code = f"{base}-{next_id:03d}"  # E.g., "LAPTOP-BAG-001"
        super().save(*args, **kwargs)

    def gst_amount(self):
        return (self.price * self.gst_percent) / 100

    def price_including_gst(self):
        return self.price + self.gst_amount()

    def __str__(self):
        return f"{self.product_code} - {self.name}" if self.product_code else self.name


class Customer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Bill(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateTimeField(default=timezone.now)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_gst = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    invoice_number = models.CharField(max_length=50, unique=True, blank=True)

    def calculate_totals(self):
        return self.items.aggregate(
            total_amount_sum=Sum(F('unit_price') * F('quantity')),
            total_gst_sum=Sum((F('unit_price') * F('quantity')) * (F('gst_percent') / 100))
        )

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            last_bill = Bill.objects.all().order_by('-id').first()
            last_id = (last_bill.id if last_bill else 0) + 1
            self.invoice_number = f"INV-{last_id:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"INV-{self.invoice_number}"

class BillItem(models.Model):
    bill = models.ForeignKey(Bill, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2)

    def line_total(self):
        return self.unit_price * self.quantity

    def line_gst(self):
        return (self.line_total() * self.gst_percent) / 100

    def line_total_with_gst(self):
        return self.line_total() + self.line_gst()
        
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
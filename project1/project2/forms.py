from django import forms
from .models import Product, Customer, Bill, BillItem


class ProductForm(forms.ModelForm):
    """Form for managing Product details."""
    class Meta:
        model = Product
        fields = ['category', 'name', 'sku', 'price', 'gst_percent', 'stock']


class CustomerForm(forms.ModelForm):
    """Form for managing Customer details."""
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'address']


class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['customer']


class BillItemForm(forms.ModelForm):
    """Form for individual Bill Items."""
    class Meta:
        model = BillItem
        fields = ['product', 'quantity']
         
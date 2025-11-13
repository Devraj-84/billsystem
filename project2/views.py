# project2/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from .models import Product, Customer, Bill, BillItem
from .forms import BillForm, ProductForm  # Added ProductForm import
from django.db.models import F, Sum
from django.utils import timezone
from datetime import timedelta
import io
# Need to import ReportLab libraries for PDF generation
from reportlab.pdfgen import canvas  # type: ignore
from reportlab.lib.pagesizes import A4  # type: ignore
from reportlab.lib.units import inch  # type: ignore

# Note: Ensure you have the 'reportlab' package installed: pip install reportlab

# --- Dashboard View (from previous discussion) ---
def dashboard(request):
    """View to show basic sales and inventory summary."""
    recent_bills = Bill.objects.order_by('-date')[:5]
    total_products = Product.objects.count()
    
    context = {
        'recent_bills': recent_bills,
        'total_products': total_products
    }
    return render(request, 'project2/dashboard.html', context)

# --- 1. Create Bill View (Reconstructed Logic) ---
def create_bill(request):
    """
    Handles the creation of a new Bill. Assumes bill items are passed via a
    POST request containing customer ID and an array of item details.
    """
    if request.method == 'POST':
        # Assume data is sent as JSON (common for billing systems)
        try:
            import json
            data = json.loads(request.body)
        except (json.JSONDecodeError, AttributeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)

        customer_id = data.get('customer')
        items_data = data.get('items', [])
        
        # 1. Create the Bill object
        customer = get_object_or_404(Customer, pk=customer_id)
        
        # Save the bill first to get an ID for bill items
        bill = Bill.objects.create(customer=customer) 

        total = 0  # Pre-GST total + GST total
        total_gst = 0  # Just the GST amount

        for item_data in items_data:
            product_pk = item_data.get('product_id')
            qty = item_data.get('quantity')

            if not product_pk or not qty or qty <= 0:
                continue

            prod = get_object_or_404(Product, pk=product_pk)
            
            # 2. Update stock and save product
            prod.stock -= qty
            prod.save() 

            # 3. Create the BillItem record (snapshot pricing)
            bi = BillItem.objects.create(
                bill=bill,
                product=prod,
                quantity=qty,
                unit_price=prod.price, 
                gst_percent=prod.gst_percent
            )

            # 4. Calculate running totals
            lt = bi.line_total()
            lg = bi.line_gst()
            total += lt  # The code fragment was adding (lt + lg) here, but for Bill.total_amount 
                         # which is PRE-GST, we should only add lt. 
            total_gst += lg

        # 5. Finalize and save Bill totals
        # NOTE: If you implemented the signal/save() logic recommended earlier, 
        # this step is redundant but included here for completeness.
        bill.total_amount = round(total, 2)
        bill.total_gst = round(total_gst, 2)
        bill.save()  # This save runs your custom save() logic and signals.

        return JsonResponse({'status': 'ok', 'bill_id': bill.id})
    
    # If not POST, render the form page
    customers = Customer.objects.all()
    products = Product.objects.all()
    context = {'customers': customers, 'products': products}
    return render(request, 'project2/create_bill.html', context)

# --- 2. Bill Detail and PDF View ---
def bill_detail(request, pk):
    """Displays bill details and generates PDF if 'format=pdf' is requested."""
    bill = get_object_or_404(Bill, pk=pk)

    if request.GET.get('format') == 'pdf':
        # --- PDF Generation Logic ---
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        p.setFont('Helvetica-Bold', 16)
        
        # Set initial y-coordinate
        y = 800
        
        # Header Info
        p.drawString(50, y, "TAX INVOICE")
        y -= 30
        p.setFont('Helvetica', 12)
        p.drawString(50, y, f"Invoice: {bill.invoice_number}")
        y -= 20
        p.drawString(50, y, f"Date: {bill.date.strftime('%Y-%m-%d %H:%M')}")
        y -= 30
        
        # Customer Info
        if bill.customer:
            p.setFont('Helvetica-Bold', 12)
            p.drawString(50, y, "Bill To:")
            p.setFont('Helvetica', 12)
            y -= 15
            p.drawString(50, y, f"{bill.customer.name}")
            y -= 15
            p.drawString(50, y, f"Phone: {bill.customer.phone}")
            y -= 30
        
        # Items Table Header
        p.setFont('Helvetica-Bold', 10)
        p.drawString(50, y, "S.No")
        p.drawString(100, y, "Item Description")
        p.drawString(300, y, "Qty")
        p.drawString(350, y, "Unit Price")
        p.drawString(450, y, "GST %")
        p.drawString(520, y, "Total (Inc. GST)")
        y -= 10
        p.line(40, y, 570, y)
        y -= 15

        # Items Rows
        p.setFont('Helvetica', 10)
        for i, item in enumerate(bill.items.all()):
            p.drawString(50, y, str(i + 1))
            p.drawString(100, y, item.product.name)
            p.drawString(300, y, str(item.quantity))
            p.drawString(350, y, f"{item.unit_price:.2f}")
            p.drawString(450, y, f"{item.gst_percent}")
            p.drawString(520, y, f"{item.line_total_with_gst():.2f}")
            y -= 15
            
            # Page break check
            if y < 50:
                p.showPage()
                p.setFont('Helvetica', 10)
                y = 800
        
        # Totals Footer
        y -= 25
        p.line(40, y, 570, y)
        y -= 15
        p.setFont('Helvetica-Bold', 12)
        p.drawString(300, y, f"Total Amount (Pre-GST):")
        p.drawString(480, y, f"₹{bill.total_amount:.2f}")
        y -= 20
        p.drawString(300, y, f"Total GST:")
        p.drawString(480, y, f"₹{bill.total_gst:.2f}")
        y -= 20
        p.drawString(300, y, f"TOTAL PAYABLE:")
        p.drawString(480, y, f"₹{bill.total_amount + bill.total_gst:.2f}")  # Final Total
        
        p.showPage()
        p.save()
        buffer.seek(0)
        
        return HttpResponse(buffer, content_type='application/pdf')

    # Default HTML view
    return render(request, 'project2/bill_detail.html', {'bill': bill})

# --- 3. Sales Data JSON Endpoint ---
def sales_data_json(request):
    """Returns total sales per day for the last 15 days for a Chart.js endpoint."""
    
    end = timezone.now()
    start = end - timedelta(days=14)
    
    # 1. Generate a list of the last 15 dates (for labels and filling missing data)
    dates = [start.date() + timedelta(days=i) for i in range(15)]
    
    # 2. Query the database to get aggregated sales data
    sales_data = Bill.objects.filter(
        date__date__range=[start.date(), end.date()]
    ).extra({'day': "date(date)"}).values('day').annotate(
        total_sales=Sum(F('total_amount') + F('total_gst'))  # Total Sales (Inc. GST)  # type: ignore
    ).order_by('day')
    
    # Convert query results into a dictionary keyed by date string
    sales_dict = {
        str(item['day']): float(item['total_sales']) 
        for item in sales_data
    }
    
    # 3. Compile final lists for JSON response
    labels = [day.strftime("%b %d") for day in dates]
    results = [sales_dict.get(str(day), 0) for day in dates]  # Use 0 for days with no sales

    return JsonResponse({
        'labels': labels,
        'sales_data': results,
        'title': 'Sales over Last 15 Days'
    })

# --- Product Management Views ---
def product_list(request):
    """Show list of all products"""
    products = Product.objects.all()
    return render(request, 'project2/product_list.html', {'products': products})  # Fixed template path to match your app

def product_create(request):
    """View to create a new product."""
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('product_list')  # Redirect to the product list after saving
    else:
        form = ProductForm()
    return render(request, 'project2/product_form.html', {'form': form})

def product_edit(request, pk):
    """View to edit an existing product."""
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            return redirect('product_list')  # Redirect to the product list after saving
    else:
        form = ProductForm(instance=product)
    return render(request, 'project2/product_form.html', {'form': form})

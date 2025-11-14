from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from .models import Product, Customer, Bill, BillItem
from .forms import BillForm, ProductForm  
from django.db.models import F, Sum
from django.utils import timezone
from datetime import timedelta
import io
from reportlab.pdfgen import canvas  
from reportlab.lib.pagesizes import A4  
from reportlab.lib.units import inch  

def home(request):
    return render(request, 'home.html')


def dashboard(request):
    """View to show basic sales and inventory summary."""
    recent_bills = Bill.objects.order_by('-date')[:5]
    total_products = Product.objects.count()
    
    context = {
        'recent_bills': recent_bills,
        'total_products': total_products
    }
    return render(request, 'project2/dashboard.html', context)

def create_bill(request):
    """
    Handles the creation of a new Bill. Assumes bill items are passed via a
    POST request containing customer ID and an array of item details.
    """
    if request.method == 'POST':
        try:
            import json
            data = json.loads(request.body)
        except (json.JSONDecodeError, AttributeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)

        customer_id = data.get('customer')
        items_data = data.get('items', [])
        
        customer = get_object_or_404(Customer, pk=customer_id)
        
        bill = Bill.objects.create(customer=customer) 

        total = 0  
        total_gst = 0  

        for item_data in items_data:
            product_pk = item_data.get('product_id')
            qty = item_data.get('quantity')

            if not product_pk or not qty or qty <= 0:
                continue

            prod = get_object_or_404(Product, pk=product_pk)
            
            prod.stock -= qty
            prod.save() 

            bi = BillItem.objects.create(
                bill=bill,
                product=prod,
                quantity=qty,
                unit_price=prod.price, 
                gst_percent=prod.gst_percent
            )

            lt = bi.line_total()
            lg = bi.line_gst()
            total += lt   
            total_gst += lg

        bill.total_amount = round(total, 2)
        bill.total_gst = round(total_gst, 2)
        bill.save()  
        return JsonResponse({'status': 'ok', 'bill_id': bill.id})
    
   
    customers = Customer.objects.all()
    products = Product.objects.all()
    context = {'customers': customers, 'products': products}
    return render(request, 'project2/create_bill.html', context)

def bill_detail(request, pk):
    """Displays bill details and generates PDF if 'format=pdf' is requested."""
    bill = get_object_or_404(Bill, pk=pk)

    if request.GET.get('format') == 'pdf':
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        p.setFont('Helvetica-Bold', 16)
        
        y = 800
        
        p.drawString(50, y, "TAX INVOICE")
        y -= 30
        p.setFont('Helvetica', 12)
        p.drawString(50, y, f"Invoice: {bill.invoice_number}")
        y -= 20
        p.drawString(50, y, f"Date: {bill.date.strftime('%Y-%m-%d %H:%M')}")
        y -= 30
        
        if bill.customer:
            p.setFont('Helvetica-Bold', 12)
            p.drawString(50, y, "Bill To:")
            p.setFont('Helvetica', 12)
            y -= 15
            p.drawString(50, y, f"{bill.customer.name}")
            y -= 15
            p.drawString(50, y, f"Phone: {bill.customer.phone}")
            y -= 30
        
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

        p.setFont('Helvetica', 10)
        for i, item in enumerate(bill.items.all()):
            p.drawString(50, y, str(i + 1))
            p.drawString(100, y, item.product.name)
            p.drawString(300, y, str(item.quantity))
            p.drawString(350, y, f"{item.unit_price:.2f}")
            p.drawString(450, y, f"{item.gst_percent}")
            p.drawString(520, y, f"{item.line_total_with_gst():.2f}")
            y -= 15
            
            if y < 50:
                p.showPage()
                p.setFont('Helvetica', 10)
                y = 800
        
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

    return render(request, 'project2/bill_detail.html', {'bill': bill})

def sales_data_json(request):
    """Returns total sales per day for the last 15 days for a Chart.js endpoint."""
    
    end = timezone.now()
    start = end - timedelta(days=14)
    
    dates = [start.date() + timedelta(days=i) for i in range(15)]
    
    sales_data = Bill.objects.filter(
        date__date__range=[start.date(), end.date()]
    ).extra({'day': "date(date)"}).values('day').annotate(
        total_sales=Sum(F('total_amount') + F('total_gst'))  # Total Sales (Inc. GST)  # type: ignore
    ).order_by('day')
    
    sales_dict = {
        str(item['day']): float(item['total_sales']) 
        for item in sales_data
    }
    
    labels = [day.strftime("%b %d") for day in dates]
    results = [sales_dict.get(str(day), 0) for day in dates]  

    return JsonResponse({
        'labels': labels,
        'sales_data': results,
        'title': 'Sales over Last 15 Days'
    })

def product_list(request):
    products = Product.objects.all()
    try:
        categories = Category.objects.all()  # type: ignore
    except Exception:
        categories = []

    return render(request, 'project2/product_list.html', {
        'products': products,
        'categories': categories,
    })


def product_create(request):
    """View to create a new product."""
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES or None)
        if form.is_valid():
            form.save()
            return redirect('project2:product_list')
    else:
        form = ProductForm()

    return render(request, 'project2/product_create.html', {'form': form})

def product_edit(request, pk):
    """View to edit an existing product."""
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES or None, instance=product)
        if form.is_valid():
            form.save()
            return redirect('project2:product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'project2/product_form.html', {'form': form, 'product': product})


def product_delete(request, pk):
    
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        return redirect('project2:product_list')
    return render(request, 'project2/product_confirm_delete.html', {'product': product})
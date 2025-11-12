# project2/urls.py

from django.urls import path
from . import views

# Critical: This namespace is needed to reference URLs in templates (e.g., {% url 'project2:dashboard' %})
app_name = 'project2' 

urlpatterns = [
    # --- 1. Core/Dashboard ---
    path('', views.dashboard, name='dashboard'),
    
    # --- 2. Product Management (CRUD) ---
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    
    # --- 3. Bill Management (Creation/Detail) ---
    path('bills/new/', views.create_bill, name='create_bill'),
    path('bills/<int:pk>/', views.bill_detail, name='bill_detail'),
    
    # --- 4. API Endpoints ---
    path('analytics/sales-data/', views.sales_data_json, name='sales_data_json'),
]

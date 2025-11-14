
from django.urls import path
from . import views

app_name = 'project2' 

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),

    path('bills/new/', views.create_bill, name='create_bill'),
    path('bills/<int:pk>/', views.bill_detail, name='bill_detail'),
    
    path('analytics/sales-data/', views.sales_data_json, name='sales_data_json'),
]

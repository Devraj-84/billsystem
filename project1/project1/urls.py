from django.contrib import admin
from django.urls import path, include  # <-- FIX 1: ADDED 'include' to the import

urlpatterns = [
    # Standard Admin route
    path('admin/', admin.site.urls),
    
    path('', include('project2.urls')), 
]
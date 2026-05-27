from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),  # Django's built-in admin (optional)
    path('', include('core.urls')),
]
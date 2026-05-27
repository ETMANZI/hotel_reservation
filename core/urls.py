from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('reserve/', views.reserve, name='reserve'),
    path('my-reservations/', views.user_reservations, name='user_reservations'),
    path('cancel-reservation/<int:reservation_id>/', views.cancel_user_reservation, name='cancel_user_reservation'),
    
    # Custom admin portal (now at /control/*)
    path('control/login/', auth_views.LoginView.as_view(template_name='admin_login.html'), name='admin_login'),
    path('control/logout/', auth_views.LogoutView.as_view(next_page='/'), name='admin_logout'),
    path('control/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('control/reservations/', views.admin_reservations, name='admin_reservations'),
    path('control/reservations/cancel/<int:reservation_id>/', views.admin_cancel_reservation, name='admin_cancel_reservation'),
    path('control/rooms/', views.admin_rooms, name='admin_rooms'),
    path('control/rooms/add/', views.admin_add_room, name='admin_add_room'),
    path('control/rooms/edit/<int:room_id>/', views.admin_edit_room, name='admin_edit_room'),
    path('control/rooms/delete/<int:room_id>/', views.admin_delete_room, name='admin_delete_room'),
    path('control/reservations/checkout/<int:reservation_id>/', views.admin_checkout_reservation, name='admin_checkout_reservation'),
    path('control/reservations/evidence/<int:reservation_id>/', views.checkout_evidence, name='checkout_evidence'),
    path('receipt/<int:reservation_id>/', views.reservation_receipt, name='reservation_receipt'),
    path('control/reservations/add/', views.admin_add_reservation, name='admin_add_reservation'),
    
]
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum, Count
from datetime import date
from .models import Room, Reservation
from .forms import ReservationForm, RoomForm, UserLookupForm
from django.http import HttpResponse

def is_admin(user):
    return user.is_authenticated and user.is_staff

# ---------- PUBLIC VIEWS ----------
def index(request):
    rooms = Room.objects.all()[:6]
    gallery_images = [
        'https://images.unsplash.com/photo-1566073771259-6a8506099945?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1618773928121-c32242e63f39?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1582719500961-5f9a5f6f1c5c?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1596394516093-501ba68a0ba6?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1571003123894-1f0594d2b5d9?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1551634979-2b11f8c946fe?w=500&h=350&fit=crop',
        'https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=500&h=350&fit=crop'
    ]
    return render(request, 'index.html', {'rooms': rooms, 'gallery_images': gallery_images})

def reserve(request):
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            try:
                reservation.total_price = reservation.num_rooms * reservation.room.price_per_night * (reservation.check_out - reservation.check_in).days
                reservation.save()
                messages.success(request, f'Reservation successful! Your code: {reservation.reservation_code}')
                return redirect('user_reservations')
            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, 'Please correct errors below.')
    else:
        form = ReservationForm()
    return render(request, 'reserve.html', {'form': form})

def user_reservations(request):
    reservation = None
    if request.method == 'POST':
        form = UserLookupForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            code = form.cleaned_data['code']
            try:
                reservation = Reservation.objects.get(guest_email=email, reservation_code=code)
                messages.success(request, 'Reservation found!')
            except Reservation.DoesNotExist:
                messages.error(request, 'No reservation found with those details.')
        else:
            messages.error(request, 'Please fill in both fields.')
    else:
        form = UserLookupForm()
    return render(request, 'user_reservations.html', {'form': form, 'reservation': reservation})

def cancel_user_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id, status='active')
    reservation.cancel()
    messages.success(request, 'Reservation cancelled. Rooms restored.')
    return redirect('user_reservations')

# ---------- ADMIN PORTAL (CUSTOM VIEWS) ----------
# @login_required
# @user_passes_test(is_admin)
def admin_dashboard(request):
    total_rooms = Room.objects.count()
    total_reservations = Reservation.objects.filter(status='active').count()
    total_revenue = Reservation.objects.filter(status='active').aggregate(Sum('total_price'))['total_price__sum'] or 0
    recent_reservations = Reservation.objects.order_by('-created_at')[:5]
    context = {
        'total_rooms': total_rooms,
        'total_reservations': total_reservations,
        'total_revenue': total_revenue,
        'recent_reservations': recent_reservations,
    }
    return render(request, 'admin_dashboard.html', context)
    # return HttpResponse("<h1>Admin Dashboard Works</h1>")

@login_required
@user_passes_test(is_admin)
def admin_reservations(request):
    reservations = Reservation.objects.all().order_by('-created_at')
    return render(request, 'admin_reservations.html', {'reservations': reservations})

@login_required
@user_passes_test(is_admin)
def admin_cancel_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if reservation.status == 'active':
        reservation.cancel()
        messages.success(request, f'Reservation {reservation.reservation_code} cancelled.')
    else:
        messages.warning(request, 'Reservation already cancelled.')
    return redirect('admin_reservations')

@login_required
@user_passes_test(is_admin)
def admin_rooms(request):
    rooms = Room.objects.all().order_by('-created_at')
    return render(request, 'admin_rooms.html', {'rooms': rooms})

@login_required
@user_passes_test(is_admin)
def admin_add_room(request):
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room added successfully.')
            return redirect('admin_rooms')
    else:
        form = RoomForm()
    return render(request, 'admin_room_form.html', {'form': form, 'title': 'Add Room'})

@login_required
@user_passes_test(is_admin)
def admin_edit_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room updated.')
            return redirect('admin_rooms')
    else:
        form = RoomForm(instance=room)
    return render(request, 'admin_room_form.html', {'form': form, 'title': 'Edit Room'})

@login_required
@user_passes_test(is_admin)
def admin_delete_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if room.reservations.filter(status='active').exists():
        messages.error(request, 'Cannot delete room with active reservations.')
    else:
        room.delete()
        messages.success(request, 'Room deleted.')
    return redirect('admin_rooms')



# @login_required
# @user_passes_test(is_admin)
# def admin_checkout_reservation(request, reservation_id):
#     reservation = get_object_or_404(Reservation, id=reservation_id, status='active')
#     reservation.checkout()   # You must have the checkout() method in the Reservation model
#     messages.success(request, f'Reservation {reservation.reservation_code} checked out. Rooms restored for future bookings.')
#     return redirect('admin_reservations')

@login_required
@user_passes_test(is_admin)
def admin_checkout_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id, status='active')
    reservation.checkout()
    messages.success(request, f'Reservation {reservation.reservation_code} checked out. Receipt generated.')
    return redirect('checkout_evidence', reservation_id=reservation.id)

@login_required
@user_passes_test(is_admin)
def checkout_evidence(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if reservation.status != 'completed':
        messages.error(request, 'Checkout evidence is only available for completed reservations.')
        return redirect('admin_reservations')
    return render(request, 'checkout_evidence.html', {'reservation': reservation})




@login_required
@user_passes_test(is_admin)
def admin_add_reservation(request):
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            try:
                # Calculate total price (same as public reserve)
                reservation.total_price = reservation.num_rooms * reservation.room.price_per_night * (reservation.check_out - reservation.check_in).days
                reservation.save()
                messages.success(request, f'Walk‑in reservation created for {reservation.guest_name}. Code: {reservation.reservation_code}')
                return redirect('admin_reservations')
            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, 'Please correct errors below.')
    else:
        form = ReservationForm()
    return render(request, 'admin_add_reservation.html', {'form': form})



def reservation_receipt(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id)
    # Optional: restrict to admin or the guest's email (via session or token)
    # For simplicity, allow admin and the guest themselves if logged in? We'll just let admin view for now.
    return render(request, 'reservation_receipt.html', {'reservation': reservation})
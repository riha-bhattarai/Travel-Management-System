
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages

from .models import TourPackage, Booking, Payment, Notification


def home(request):
    return render(request, 'travel/home.html')


@login_required
def dashboard(request):
    bookings = Booking.objects.filter(user=request.user)

    total_bookings = bookings.count()
    pending_bookings = bookings.filter(status='Pending').count()
    confirmed_bookings = bookings.filter(status='Confirmed').count()

    total_payments = Payment.objects.filter(
        booking__user=request.user
    ).count()

    available_seats = sum(
        package.available_seats
        for package in TourPackage.objects.all()
    )

    return render(
        request,
        'travel/dashboard.html',
        {
            'bookings': bookings,
            'total_bookings': total_bookings,
            'pending_bookings': pending_bookings,
            'confirmed_bookings': confirmed_bookings,
            'total_payments': total_payments,
            'available_seats': available_seats,
        }
    )


def packages(request):
    search_query = request.GET.get('search', '')

    if search_query:
        tour_packages = TourPackage.objects.filter(
            package_name__icontains=search_query
        )
    else:
        tour_packages = TourPackage.objects.all()

    return render(
        request,
        'travel/packages.html',
        {'tour_packages': tour_packages}
    )


@login_required
def booking(request, package_id):
    package = get_object_or_404(TourPackage, id=package_id)

    if request.method == 'POST':
        if timezone.localdate() >= package.start_date:
            messages.error(
                request,
                'Booking Closed — This tour has already started.'
            )
            return redirect('packages')

        customer_name = request.POST.get('customer_name')
        customer_email = request.POST.get('customer_email')

        try:
            number_of_people = int(
                request.POST.get('number_of_people', 1)
            )
        except (TypeError, ValueError):
            messages.error(request, 'Enter a valid number of people.')
            return redirect('booking', package_id=package.id)

        transportation_upgrade = request.POST.get(
            'transportation_upgrade', 'None'
        )

        if number_of_people <= 0:
            messages.error(
                request,
                'Number of people must be at least 1.'
            )
            return redirect('booking', package_id=package.id)

        if number_of_people > package.available_seats:
            messages.error(request, 'Not enough seats available.')
            return redirect('booking', package_id=package.id)

        transportation_prices = {
            'None': 0,
            'Tourist Van': 2000,
            'Private Jeep/Car': 5000,
            'Domestic Flight': 10000,
        }

        transportation_price = transportation_prices.get(
            transportation_upgrade
        )

        if transportation_price is None:
            messages.error(request, 'Invalid transportation option.')
            return redirect('booking', package_id=package.id)

        total_transportation_price = (
            transportation_price * number_of_people
        )

        Booking.objects.create(
            user=request.user,
            customer_name=customer_name,
            customer_email=customer_email,
            tour_package=package,
            number_of_people=number_of_people,
            transportation_upgrade=transportation_upgrade,
            transportation_price=total_transportation_price,
            status='Pending'
        )

        package.available_seats -= number_of_people
        package.save()

        Notification.objects.create(
            user=request.user,
            message=(
                f'New booking: {request.user.username} booked '
                f'{package.package_name}.'
            ),
            activity_type='Booking'
        )

        messages.success(
            request,
            'Your booking has been created successfully.'
        )
        return redirect('my_bookings')

    return render(
        request,
        'travel/booking.html',
        {'package': package}
    )


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('register')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        Notification.objects.create(
            user=user,
            message=f'New customer registered: {user.username}',
            activity_type='Registration'
        )

        messages.success(
            request,
            'Registration successful. Please login.'
        )
        return redirect('login')

    return render(request, 'travel/register.html')


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'travel/login.html')


def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')

        messages.error(
            request,
            'Invalid admin username or password.'
        )

    return render(request, 'travel/admin_login.html')


def admin_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the admin dashboard.'
        )
        return redirect('dashboard')

    total_users = User.objects.count()
    total_packages = TourPackage.objects.count()
    total_bookings = Booking.objects.count()
    total_payments = Payment.objects.count()

    available_seats = sum(
        package.available_seats
        for package in TourPackage.objects.all()
    )

    recent_bookings = Booking.objects.select_related(
        'tour_package', 'user'
    ).order_by('-booking_date')[:5]

    notifications = Notification.objects.order_by(
        '-created_at'
    )[:10]

    unread_notifications_count = Notification.objects.filter(
        is_read=False
    ).count()

    return render(
        request,
        'travel/admin_dashboard.html',
        {
            'total_users': total_users,
            'total_packages': total_packages,
            'total_bookings': total_bookings,
            'total_payments': total_payments,
            'available_seats': available_seats,
            'recent_bookings': recent_bookings,
            'notifications': notifications,
            'unread_notifications_count': unread_notifications_count,
        }
    )


@login_required
def admin_notifications(request):
    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access notifications.'
        )
        return redirect('dashboard')

    notifications = Notification.objects.order_by('-created_at')

    unread_notifications_count = notifications.filter(
        is_read=False
    ).count()

    return render(
        request,
        'travel/admin_notifications.html',
        {
            'notifications': notifications,
            'unread_notifications_count': unread_notifications_count,
        }
    )


@login_required
def user_logout(request):
    logout(request)
    return redirect('login')


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(
        user=request.user
    ).select_related(
        'tour_package'
    ).order_by('-booking_date')

    for customer_booking in bookings:
        customer_booking.total_amount = (
            customer_booking.tour_package.price
            * customer_booking.number_of_people
        ) + customer_booking.transportation_price

        latest_payment = Payment.objects.filter(
            booking=customer_booking
        ).order_by('-payment_date').first()

        if latest_payment:
            customer_booking.payment_status = latest_payment.status
        else:
            customer_booking.payment_status = 'Pending'

    return render(
        request,
        'travel/my_bookings.html',
        {'bookings': bookings}
    )


@login_required
def payment(request, booking_id):
    customer_booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user
    )

    total_amount = (
        customer_booking.tour_package.price
        * customer_booking.number_of_people
    ) + customer_booking.transportation_price

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')

        Payment.objects.create(
            booking=customer_booking,
            amount=total_amount,
            payment_method=payment_method,
            status='Paid'
        )

        customer_booking.status = 'Confirmed'
        customer_booking.save()

        Notification.objects.create(
            user=request.user,
            message=(
                f'Payment recorded for booking '
                f'#{customer_booking.id} by {request.user.username}.'
            ),
            activity_type='Payment'
        )

        messages.success(
            request,
            'Payment completed successfully.'
        )
        return redirect('my_bookings')

    return render(
        request,
        'travel/payment.html',
        {
            'booking': customer_booking,
            'total_amount': total_amount,
        }
    )


def admin_users(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the admin users page.'
        )
        return redirect('dashboard')

    users = User.objects.all().order_by('-date_joined')

    return render(
        request,
        'travel/admin_users.html',
        {'users': users}
    )


def admin_packages(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the admin packages page.'
        )
        return redirect('dashboard')

    packages = TourPackage.objects.all().order_by('start_date')

    return render(
        request,
        'travel/admin_packages.html',
        {'packages': packages}
    )


def admin_bookings(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the admin bookings page.'
        )
        return redirect('dashboard')

    bookings = Booking.objects.all().order_by('-booking_date')

    return render(
        request,
        'travel/admin_bookings.html',
        {
            'bookings': bookings,
            'total_bookings': bookings.count(),
            'pending_bookings': bookings.filter(
                status='Pending'
            ).count(),
            'confirmed_bookings': bookings.filter(
                status='Confirmed'
            ).count(),
        }
    )


def admin_reports(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the reports page.'
        )
        return redirect('dashboard')

    total_users = User.objects.count()
    total_packages = TourPackage.objects.count()
    total_bookings = Booking.objects.count()

    confirmed_bookings = Booking.objects.filter(
        status='Confirmed'
    ).count()

    pending_bookings = Booking.objects.filter(
        status='Pending'
    ).count()

    paid_payments = Payment.objects.filter(status='Paid')
    total_payments = paid_payments.count()
    total_revenue = sum(p.amount for p in paid_payments)

    return render(
        request,
        'travel/admin_reports.html',
        {
            'total_users': total_users,
            'total_packages': total_packages,
            'total_bookings': total_bookings,
            'confirmed_bookings': confirmed_bookings,
            'pending_bookings': pending_bookings,
            'total_payments': total_payments,
            'total_revenue': total_revenue,
        }
    )


def admin_payments(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to access the payments page.'
        )
        return redirect('dashboard')

    payments = Payment.objects.select_related(
        'booking', 'booking__tour_package'
    ).order_by('-payment_date')

    paid_payments = payments.filter(status='Paid')

    return render(
        request,
        'travel/admin_payments.html',
        {
            'payments': payments,
            'total_payments': payments.count(),
            'completed_payments': paid_payments.count(),
            'pending_payments': payments.filter(
                status='Pending'
            ).count(),
            'total_revenue': sum(p.amount for p in paid_payments),
        }
    )


@login_required
def my_payments(request):
    payments = Payment.objects.filter(
        booking__user=request.user
    ).select_related(
        'booking', 'booking__tour_package'
    ).order_by('-payment_date')

    return render(
        request,
        'travel/my_payments.html',
        {'payments': payments}
    )


def admin_add_package(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to add packages.'
        )
        return redirect('dashboard')

    if request.method == 'POST':
        TourPackage.objects.create(
            package_name=request.POST.get('package_name'),
            destination=request.POST.get('destination'),
            description=request.POST.get('description'),
            duration=request.POST.get('duration'),
            price=request.POST.get('price'),
            available_seats=request.POST.get('available_seats'),
            start_date=request.POST.get('start_date')
        )

        messages.success(request, 'Package added successfully.')
        return redirect('admin_packages')

    return render(request, 'travel/admin_add_package.html')


def admin_delete_package(request, package_id):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    if not request.user.is_staff:
        messages.error(
            request,
            'You are not authorized to delete packages.'
        )
        return redirect('dashboard')

    if request.method == 'POST':
        package = get_object_or_404(
            TourPackage,
            id=package_id
        )
        package.delete()

        messages.success(request, 'Package deleted successfully.')

    return redirect('admin_packages')

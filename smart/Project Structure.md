## Project Directory Structure

```
smartclean/
├── manage.py                # Django project management script
├── requirements.txt         # Python dependencies
├── apps/                    # Main Django apps
│   ├── accounts/            # User accounts, profiles, addresses
│   ├── admin_panel/         # Admin dashboard, management views, custom tags
│   ├── bookings/            # Booking models, logic, and management
│   ├── core/                # Core site content (about, contact, home)
│   ├── notifications/       # Notification system for users and admins
│   ├── payments/            # Payment processing, models, and logic
│   ├── reviews/             # Review and rating system
│   └── __init__.py
├── templates/               # All HTML templates (admin, customer, worker, etc.)
│   ├── admin/               # Admin panel templates (bookings, payments, reviews, etc.)
│   ├── bookings/            # Booking-related templates
│   ├── dashboard/           # Dashboard templates for different user roles
│   ├── reviews/             # Review templates
│   ├── registration/        # Login, signup, registration templates
│   ├── notifications/       # Notification templates
│   ├── core/                # Core site templates (about, contact, home)
│   ├── customer/            # Customer dashboard and related templates
│   ├── payments/            # Payment and invoice templates
│   ├── accounts/            # Account/profile templates
│   ├── base.html            # Main base template
│   ├── base_admin.html      # Admin base template
│   └── base_worker.html     # Worker base template
├── static/                  # Static files (CSS, JS, images)
│   ├── css/                 # Stylesheets
│   ├── js/                  # JavaScript files
│   └── images/              # Image assets
├── media/                   # User-uploaded files (profile images, etc.)
│   └── profiles/            # Profile images
├── smartclean/              # Django project settings and entry points
│   ├── settings.py          # Django settings
│   ├── urls.py              # Project URL configuration
│   ├── wsgi.py              # WSGI entry point
│   └── asgi.py              # ASGI entry point
├── run_project.py           # Project run script (custom)
├── setup_mysql.py           # MySQL setup script
├── setup_demo_data.py       # Demo data setup script
├── Readme.md                # Project documentation
└── Project Structure.md     # This file
```

### App Descriptions
- **accounts**: User registration, authentication, profiles, and addresses.
- **admin_panel**: Admin dashboard, management of users, bookings, payments, reviews, services, and custom template tags.
- **bookings**: Booking creation, management, and logic.
- **core**: Static site content (about, contact, home).
- **notifications**: System for sending and managing notifications.
- **payments**: Payment processing, history, and logic (including split logic for advance/balance and worker share).
- **reviews**: Customer and worker reviews, ratings, and related features.

### Other
- **templates/**: All HTML templates for admin, customer, worker, and shared pages.
- **static/**: CSS, JS, and image assets.
- **media/**: User-uploaded files (profile images, etc.).
- **smartclean/**: Django project settings and entry points.

"""Populate the database with entirely fictional demo data.

    python manage.py seed_demo            # refuses to run on a non-empty database
    python manage.py seed_demo --force    # adds demo data anyway

Nothing here comes from a real business: names, VINs, phone numbers and
e-mail addresses are invented (e-mails use the reserved example.com domain).
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from cars.models import Car
from customers.models import Customer, CustomerEmail
from invoices.models import Invoice, InvoiceItem
from users.models import User

CUSTOMERS = [
    ('Northline Motors', 'Mississauga'),
    ('Lakeshore Auto Group', 'Toronto'),
    ('Maple Ridge Hyundai', 'Markham'),
    ('Harbour City Nissan', 'Hamilton'),
    ('Summit Premium Cars', 'Vaughan'),
    ('Eastgate Honda', 'Oshawa'),
    ('Pinecrest Auto Sales', 'Barrie'),
    ('Riverside Imports', 'Oakville'),
    ('CASH CUSTOMER', 'Toronto'),
]

MAKES = [
    ('Toyota', ['Camry', 'RAV4', 'Corolla']),
    ('Honda', ['Civic', 'CR-V', 'Accord']),
    ('Hyundai', ['Tucson', 'Elantra', 'Palisade']),
    ('Nissan', ['Rogue', 'Altima', 'Pathfinder']),
    ('Ford', ['F-150', 'Escape', 'Explorer']),
    ('BMW', ['X3', '330i', 'X5']),
    ('Tesla', ['Model 3', 'Model Y']),
]

SERVICES = [
    ('Window tint - full vehicle', 220, 380),
    ('Window tint - front two windows', 90, 150),
    ('Windshield tint strip', 40, 70),
    ('Paint protection film - hood and fenders', 650, 950),
    ('Paint protection film - full front end', 1400, 2200),
    ('Security film installation', 280, 520),
    ('Ceramic coating', 450, 900),
    ('Remove old tint and adhesive', 120, 240),
    ('Headlight tint', 80, 140),
]

STAFF = [
    ('Alex', 'Morgan'),
    ('Sam', 'Taylor'),
    ('Jordan', 'Lee'),
]


class Command(BaseCommand):
    help = 'Create fictional demo users, customers, cars and invoices.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Run even if invoices already exist.')
        parser.add_argument('--password', default='demo-pass-123', help='Password for the demo users.')
        parser.add_argument('--invoices', type=int, default=70, help='How many invoices to create.')

    def handle(self, *args, **opts):
        if Invoice.objects.exists() and not opts['force']:
            raise CommandError('Database already has invoices. Use --force to add demo data anyway.')

        rng = random.Random(2026)  # deterministic: same demo data every time
        password = opts['password']

        owner, _ = User.objects.get_or_create(
            email='owner@example.com',
            defaults={'first_name': 'Demo', 'last_name': 'Owner', 'role': 'owner', 'is_staff': True},
        )
        owner.set_password(password)
        owner.save()

        staff_users = []
        for first, last in STAFF:
            u, _ = User.objects.get_or_create(
                email=f'{first.lower()}.{last.lower()}@example.com',
                defaults={'first_name': first, 'last_name': last, 'role': 'staff'},
            )
            u.set_password(password)
            u.save()
            staff_users.append(u)

        customers = []
        for i, (name, city) in enumerate(CUSTOMERS, start=1):
            c = Customer.objects.create(
                name=name.upper(),
                company=name,
                phone=f'(555) 010-{1000 + i}',
                address=f'{100 + i * 7} Example Avenue',
                city=city,
                province='ON',
                postal_code=f'M{i}A {i}B{i}',
            )
            slug = name.lower().replace(' ', '.')
            CustomerEmail.objects.create(customer=c, email=f'accounts@{slug}.example.com', is_primary=True)
            if i % 3 == 0:
                CustomerEmail.objects.create(customer=c, email=f'manager@{slug}.example.com')
            customers.append(c)

        vin_alphabet = 'ABCDEFGHJKLMNPRSTUVWXYZ0123456789'
        cars = {}
        for c in customers:
            cars[c.pk] = []
            for _ in range(rng.randint(3, 6)):
                make, models_ = rng.choice(MAKES)
                cars[c.pk].append(Car.objects.create(
                    customer=c,
                    make=make,
                    model=rng.choice(models_),
                    year=rng.randint(2019, 2026),
                    stock_number=f'{rng.choice("ABCDEFG")}{rng.randint(1000, 9999)}',
                    vin=''.join(rng.choice(vin_alphabet) for _ in range(17)),
                ))

        today = timezone.localdate()
        created = 0
        for n in range(opts['invoices']):
            customer = rng.choice(customers)
            car = rng.choice(cars[customer.pk])
            # A few invoices dated today so the dashboard is never empty; the rest span four months.
            day = today if n < 8 else today - timedelta(days=rng.randint(0, 120))
            roll = rng.random()
            status = 'final' if roll < 0.88 else ('draft' if roll < 0.95 else 'cancelled')
            inv = Invoice.objects.create(
                customer=customer,
                car=car,
                created_by=rng.choice([owner] + staff_users),
                work_completed_by=rng.choice(staff_users),
                status=status,
                invoice_date=day,
                email_sent=status == 'final' and rng.random() < 0.6,
                po_number=f'PO-{rng.randint(10000, 99999)}' if rng.random() < 0.25 else '',
            )
            for desc, low, high in rng.sample(SERVICES, rng.randint(1, 3)):
                price = Decimal(rng.randrange(low, high + 1, 5))
                InvoiceItem.objects.create(invoice=inv, description=desc, price=price)
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Created {len(staff_users) + 1} users, {len(customers)} customers, '
            f'{sum(len(v) for v in cars.values())} cars and {created} invoices.'
        ))
        self.stdout.write(f'Log in as owner@example.com with the password "{password}" (demo data only).')

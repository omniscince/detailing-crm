from datetime import date
from decimal import Decimal

from django.core import mail
from django.core.management import call_command
from django.http import QueryDict
from django.test import TestCase, override_settings
from django.urls import reverse

from customers.models import Customer
from invoices.models import Invoice, InvoiceItem
from invoices.views import filter_invoices
from users.models import User


def make_invoice(customer, user, status='final', price='100.00', day=date(2026, 3, 15)):
    inv = Invoice.objects.create(customer=customer, created_by=user, work_completed_by=user,
                                 status=status, invoice_date=day)
    InvoiceItem.objects.create(invoice=inv, description='Window tint', price=Decimal(price))
    return inv


class InvoiceMathTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('staff@example.com', 'pw', role='staff')
        self.customer = Customer.objects.create(name='ACME MOTORS')

    @override_settings(HST_RATE=Decimal('0.13'))
    def test_hst_and_total_use_configured_rate(self):
        inv = make_invoice(self.customer, self.user, price='200.00')
        self.assertEqual(inv.subtotal, Decimal('200.00'))
        self.assertEqual(inv.hst, Decimal('26.00'))
        self.assertEqual(inv.total, Decimal('226.00'))

    @override_settings(HST_RATE=Decimal('0'))
    def test_zero_rate_means_no_tax(self):
        inv = make_invoice(self.customer, self.user, price='200.00')
        self.assertEqual(inv.hst, Decimal('0.00'))
        self.assertEqual(inv.total, Decimal('200.00'))

    def test_invoice_numbers_are_sequential_per_year(self):
        a = make_invoice(self.customer, self.user)
        b = make_invoice(self.customer, self.user)
        year_a, num_a = a.invoice_number.split('-')
        year_b, num_b = b.invoice_number.split('-')
        self.assertEqual(year_a, year_b)
        self.assertEqual(int(num_b), int(num_a) + 1)

    def test_due_date_defaults_to_one_month_after_invoice_date(self):
        inv = make_invoice(self.customer, self.user, day=date(2026, 1, 31))
        self.assertEqual(inv.due_date, date(2026, 2, 28))


class ReportFilterTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('staff@example.com', 'pw', role='staff')
        self.customer = Customer.objects.create(name='ACME MOTORS')
        self.final = make_invoice(self.customer, self.user, 'final')
        self.draft = make_invoice(self.customer, self.user, 'draft')
        self.cancelled = make_invoice(self.customer, self.user, 'cancelled')

    def test_cancelled_and_draft_are_excluded_by_default(self):
        found = set(filter_invoices(QueryDict('')).values_list('pk', flat=True))
        self.assertEqual(found, {self.final.pk})

    def test_date_range_overrides_month_and_year(self):
        old = make_invoice(self.customer, self.user, day=date(2025, 6, 1))
        params = QueryDict('month=3&year=2026&date_from=2025-06-01&date_to=2025-06-30')
        found = set(filter_invoices(params).values_list('pk', flat=True))
        self.assertEqual(found, {old.pk})


class AccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user('owner@example.com', 'pw', role='owner')

    def test_anonymous_users_are_redirected_to_login(self):
        for name in ('dashboard', 'invoice_list', 'monthly_report'):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, name)
            self.assertIn('/login/', resp['Location'])

    def test_owner_can_open_main_pages(self):
        self.client.force_login(self.owner)
        for name in ('dashboard', 'invoice_list', 'monthly_report', 'crew_report', 'customer_report'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_invoice_pdf_is_a_pdf(self):
        customer = Customer.objects.create(name='ACME MOTORS')
        inv = make_invoice(customer, self.owner)
        self.client.force_login(self.owner)
        resp = self.client.get(reverse('invoice_pdf', args=[inv.pk]))
        self.assertEqual(resp['Content-Type'], 'application/pdf')
        self.assertTrue(resp.content.startswith(b'%PDF'))


class SeedDemoTests(TestCase):
    def test_seed_demo_creates_fictional_data_only(self):
        call_command('seed_demo', invoices=10, verbosity=0)
        self.assertEqual(Invoice.objects.count(), 10)
        self.assertTrue(all(u.email.endswith('@example.com') for u in User.objects.all()))
        outbox_untouched = len(mail.outbox) == 0
        self.assertTrue(outbox_untouched)

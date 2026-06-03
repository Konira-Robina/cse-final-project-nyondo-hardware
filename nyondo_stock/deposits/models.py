from django.db import models
from stock.models import Product


class DepositCustomer(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    nin = models.CharField(max_length=14, unique=True)
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True)
    employer = models.CharField(max_length=200, blank=True)
    registration_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.nin})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def total_deposited(self):
        return sum(d.amount_paid for d in self.deposits.all())

class DepositRecord(models.Model):
    customer = models.ForeignKey(
        DepositCustomer,
        on_delete=models.CASCADE,
        related_name='deposits'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        limit_choices_to={'is_deposit_eligible': True}
    )
    target_quantity = models.PositiveIntegerField(default=1)
    target_amount = models.DecimalField(
        max_digits=14, decimal_places=2,
        editable=False, default=0
    )
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2)
    receipt_number = models.CharField(
        max_length=20, unique=True, editable=False
    )
    payment_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    is_fulfilled = models.BooleanField(default=False)

    def __str__(self):
        return (
            f"{self.customer.full_name} — "
            f"{self.amount_paid} UGX on "
            f"{self.payment_date.strftime('%d/%m/%Y')}"
        )

    @property
    def balance_remaining(self):
        # Sum all payments for this product by this customer
        total_paid = sum(
            d.amount_paid for d in
            self.customer.deposits.filter(
                product=self.product,
                is_fulfilled=False
            )
        )
        return max(self.target_amount - total_paid, 0)

    @property
    def is_complete(self):
        # Check if total paid across all records
        # for this product meets the target
        total_paid = sum(
            d.amount_paid for d in
            self.customer.deposits.filter(
                product=self.product,
                is_fulfilled=False
            )
        )
        return total_paid >= self.target_amount

    @property
    def progress_percent(self):
        total_paid = sum(
            d.amount_paid for d in
            self.customer.deposits.filter(
                product=self.product,
                is_fulfilled=False
            )
        )
        if self.target_amount <= 0:
            return 0
        percent = (total_paid / self.target_amount) * 100
        return min(int(percent), 100)

    def save(self, *args, **kwargs):
        self.target_amount = self.product.retail_price * self.target_quantity
        if not self.receipt_number:
            import datetime
            today = datetime.date.today().strftime('%Y%m%d')
            last = DepositRecord.objects.filter(
                receipt_number__startswith=f'DEP-{today}'
            ).count()
            self.receipt_number = f'DEP-{today}-{str(last + 1).zfill(4)}'
        super().save(*args, **kwargs)


class GoodsPickup(models.Model):
    deposit = models.ForeignKey(
        DepositRecord,
        on_delete=models.CASCADE,
        related_name='pickups'
    )
    quantity_picked = models.PositiveIntegerField()
    amount_used = models.DecimalField(max_digits=14, decimal_places=2)
    pickup_date = models.DateTimeField(auto_now_add=True)
    served_by = models.CharField(max_length=100)
    notes = models.TextField(blank=True)

    def __str__(self):
        return (
            f"Pickup by {self.deposit.customer.full_name} "
            f"on {self.pickup_date.strftime('%d/%m/%Y')}"
        )
    
@property
def individual_progress_percent(self):
    """
    Shows what percentage THIS specific deposit
    contributed towards the target.
    Used for historical display — not cumulative.
    """
    if self.target_amount <= 0:
        return 0
    percent = (self.amount_paid / self.target_amount) * 100
    return min(int(percent), 100)

@property
def cumulative_progress_percent(self):
    """
    Shows total progress across ALL deposits
    for this product. Used to determine readiness.
    """
    total_paid = sum(
        d.amount_paid for d in
        self.customer.deposits.filter(
            product=self.product,
            is_fulfilled=False
        )
    )
    if self.target_amount <= 0:
        return 0
    percent = (total_paid / self.target_amount) * 100
    return min(int(percent), 100)

@property
def progress_percent(self):
    """
    Keep this for backward compatibility
    but now returns individual progress.
    """
    return self.individual_progress_percent

@property
def running_total_percent(self):
    """
    Cumulative progress up to and including this deposit.
    Frozen at the point this payment was made.
    Uses payment_date order to determine sequence.
    """
    # Use saved target amount or recalculate
    target = self.target_amount
    if not target or target <= 0:
        target = self.product.retail_price * self.target_quantity

    if target <= 0:
        return 0

    # Get all deposits for this product by this customer
    # ordered by date — this determines the sequence
    all_deposits = list(
        self.customer.deposits.filter(
            product=self.product
        ).order_by('payment_date', 'pk')
    )

    # Add up amounts until we reach this deposit
    running_total = 0
    for d in all_deposits:
        running_total += d.amount_paid
        if d.pk == self.pk:
            break

    percent = (running_total / target) * 100
    return min(round(percent, 1), 100)


@property
def running_total_amount(self):
    """Cumulative amount paid up to this deposit."""
    all_deposits = list(
        self.customer.deposits.filter(
            product=self.product
        ).order_by('payment_date', 'pk')
    )

    running_total = 0
    for d in all_deposits:
        running_total += d.amount_paid
        if d.pk == self.pk:
            break

    return running_total
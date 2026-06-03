from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import DepositCustomer, DepositRecord, GoodsPickup
from .forms import DepositCustomerForm, DepositRecordForm, DepositRecordEditForm
from stock.views import role_required
from notifications.utils import notify_new_deposit, notify_deposit_ready


@role_required(['admin', 'sales_attendant'])
def customer_list(request):
    search = request.GET.get('search', '')
    customers = DepositCustomer.objects.filter(is_active=True)

    if search:
        customers = customers.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(nin__icontains=search) |
            Q(phone__icontains=search) |
            Q(employer__icontains=search)
        )

    return render(request, 'deposits/customer_list.html', {
        'customers': customers,
        'search': search,
        'total_count': customers.count(),
    })


@role_required(['admin', 'sales_attendant'])
def customer_register(request):
    form = DepositCustomerForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, "Customer registered for deposit scheme.")
            return redirect('customer_list')
    return render(request, 'deposits/customer_form.html', {
        'form': form,
        'title': 'Register Deposit Customer',
    })

@role_required(['admin', 'sales_attendant'])
def customer_detail(request, pk):
    customer = get_object_or_404(DepositCustomer, pk=pk)
    deposits = customer.deposits.all().order_by('-payment_date')
    total_deposited = customer.total_deposited()

    # Group active deposits by product
    # to show one progress per product
    from collections import defaultdict
    product_summary = defaultdict(lambda: {
        'total_paid': 0,
        'target_amount': 0,
        'target_quantity': 0,
        'product': None,
        'is_complete': False,
        'is_fulfilled': False,
        'progress': 0,
    })

    for deposit in deposits:
        key = deposit.product.pk
        product_summary[key]['product'] = deposit.product
        product_summary[key]['total_paid'] += deposit.amount_paid
        product_summary[key]['target_amount'] = deposit.target_amount
        product_summary[key]['target_quantity'] = deposit.target_quantity
        product_summary[key]['is_fulfilled'] = deposit.is_fulfilled
        if deposit.target_amount > 0:
            pct = (
                product_summary[key]['total_paid'] /
                deposit.target_amount * 100
            )
            product_summary[key]['progress'] = min(int(pct), 100)
        product_summary[key]['is_complete'] = (
            product_summary[key]['total_paid'] >=
            deposit.target_amount
        )

    return render(request, 'deposits/customer_detail.html', {
        'customer': customer,
        'deposits': deposits,
        'total_deposited': total_deposited,
        'product_summary': product_summary.values(),
    })


@role_required(['admin'])
def customer_edit(request, pk):
    customer = get_object_or_404(DepositCustomer, pk=pk)
    form = DepositCustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, "Customer details updated.")
            return redirect('customer_detail', pk=customer.pk)
    return render(request, 'deposits/customer_form.html', {
        'form': form,
        'title': f'Edit — {customer.full_name}',
    })


@role_required(['admin'])
def customer_deactivate(request, pk):
    customer = get_object_or_404(DepositCustomer, pk=pk)
    if request.method == 'POST':
        customer.is_active = not customer.is_active
        customer.save()
        status = "activated" if customer.is_active else "deactivated"
        messages.success(request, f"Customer {status}.")
        return redirect('customer_detail', pk=customer.pk)
    return render(request, 'deposits/customer_confirm_deactivate.html', {
        'customer': customer,
    })

@role_required(['admin', 'sales_attendant'])
def deposit_record(request, customer_pk):
    customer = get_object_or_404(DepositCustomer, pk=customer_pk)

    # Get last unfulfilled deposit for pre-filling
    last_deposit = customer.deposits.filter(
        is_fulfilled=False
    ).order_by('-payment_date').first()

    initial = {}
    if last_deposit:
        initial = {
            'product': last_deposit.product,
            'target_quantity': last_deposit.target_quantity,
        }

    form = DepositRecordForm(request.POST or None, initial=initial)

    if request.method == 'POST':
        if form.is_valid():
            product = form.cleaned_data['product']
            target_quantity = form.cleaned_data['target_quantity']

            # Calculate target amount
            target_amount = product.retail_price * target_quantity

            # Sum all existing unfulfilled deposits for this product
            total_already_paid = sum(
                d.amount_paid for d in
                customer.deposits.filter(
                    product=product,
                    is_fulfilled=False
                )
            )

            # Block if already fully paid
            if total_already_paid >= target_amount:
                messages.error(
                    request,
                    f"{customer.full_name} has already fully paid "
                    f"UGX {target_amount:,.0f} for "
                    f"{target_quantity} {product.get_unit_display()}(s) "
                    f"of {product.name}. "
                    f"Please process the goods pickup first before "
                    f"starting a new deposit cycle."
                )
                return redirect('customer_detail', pk=customer.pk)

            # Check new amount does not exceed remaining balance
            amount_paid = form.cleaned_data['amount_paid']
            balance_remaining = target_amount - total_already_paid

            if amount_paid > balance_remaining:
                form.add_error(
                    'amount_paid',
                    f"Amount paid (UGX {amount_paid:,.0f}) exceeds "
                    f"the remaining balance of "
                    f"UGX {balance_remaining:,.0f}. "
                    f"Maximum you can deposit today is "
                    f"UGX {balance_remaining:,.0f}."
                )
            else:
                deposit = form.save(commit=False)
                deposit.customer = customer
                deposit.save()

                messages.success(
                    request,
                    f"Deposit of UGX {deposit.amount_paid:,.0f} recorded. "
                    f"Receipt #{deposit.receipt_number}."
                )

                notify_new_deposit(deposit)
                notify_deposit_ready(deposit)

                return redirect('deposit_receipt', pk=deposit.pk)

    return render(request, 'deposits/deposit_form.html', {
        'form': form,
        'customer': customer,
        'last_deposit': last_deposit,
    })
         

@role_required(['admin', 'sales_attendant'])
def deposit_receipt(request, pk):
    deposit = get_object_or_404(DepositRecord, pk=pk)
    return render(request, 'deposits/deposit_receipt.html', {
        'deposit': deposit,
    })

@role_required(['admin', 'sales_attendant'])
def deposit_receipt_print(request, pk):
    deposit = get_object_or_404(DepositRecord, pk=pk)
    return render(request, 'deposits/deposit_receipt_print.html', {
        'deposit': deposit,
    })


@role_required(['admin', 'sales_attendant'])
def goods_pickup(request, deposit_pk):
    deposit = get_object_or_404(DepositRecord, pk=deposit_pk)

    if request.method == 'POST':

        # Check if already fulfilled
        if deposit.is_fulfilled:
            messages.error(
                request,
                "This deposit has already been fulfilled."
            )
            return redirect('customer_detail', pk=deposit.customer.pk)

        # Check payment is complete
        if not deposit.is_complete:
            messages.error(
                request,
                f"Customer has not deposited enough. "
                f"Balance remaining: "
                f"UGX {deposit.balance_remaining:,.0f}."
            )
            return redirect('customer_detail', pk=deposit.customer.pk)

        # Check stock availability
        quantity = deposit.target_quantity
        if quantity > deposit.product.quantity_in_stock:
            messages.error(
                request,
                f"Only {deposit.product.quantity_in_stock} "
                f"{deposit.product.get_unit_display()}(s) available. "
                f"Cannot release {quantity} units."
            )
            return redirect('customer_detail', pk=deposit.customer.pk)

        # Create pickup record
        GoodsPickup.objects.create(
            deposit=deposit,
            quantity_picked=quantity,
            amount_used=deposit.target_amount,
            served_by=request.user.get_full_name(),
        )

        # Reduce stock
        deposit.product.quantity_in_stock -= quantity
        deposit.product.save()

        # Mark ALL deposit records for this product
        # as fulfilled — prevents duplicate pickups
        deposit.customer.deposits.filter(
            product=deposit.product,
            is_fulfilled=False
        ).update(is_fulfilled=True)

        messages.success(
            request,
            f"Goods pickup recorded. "
            f"{quantity} {deposit.product.get_unit_display()}(s) of "
            f"{deposit.product.name} released to "
            f"{deposit.customer.full_name}. "
            f"All related deposit records marked as fulfilled."
        )
        return redirect('customer_detail', pk=deposit.customer.pk)

    return render(request, 'deposits/goods_pickup.html', {
        'deposit': deposit,
    })

@role_required(['admin'])
def deposit_record_edit(request, pk):
    deposit = get_object_or_404(DepositRecord, pk=pk)

    # Cannot edit a fulfilled deposit
    if deposit.is_fulfilled:
        messages.error(
            request,
            "Cannot edit a fulfilled deposit record."
        )
        return redirect('customer_detail', pk=deposit.customer.pk)

    form = DepositRecordEditForm(
        request.POST or None,
        instance=deposit
    )

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Deposit record updated successfully."
            )
            return redirect('customer_detail', pk=deposit.customer.pk)

    return render(request, 'deposits/deposit_record_edit.html', {
        'form': form,
        'deposit': deposit,
    })
from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, F, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from .forms import PartUsedForm, style
from .models import Customer, Invoice, PartUsed, ServiceRecord, SparePart, Vehicle

REGISTRY = {
    "customers": (Customer, ["name", "phone", "email", "address"], "Customers"),
    "vehicles": (Vehicle, ["customer", "reg_no", "make_model", "year"], "Vehicles"),
    "parts": (SparePart, ["name", "price", "stock", "reorder_level"], "Spare parts"),
    "services": (ServiceRecord, ["vehicle", "service_date", "description", "labour_charge", "status"], "Services"),
}


def crud(key):
    model, fields, title = REGISTRY[key]
    ctx = {"title": title, "key": key, "cols": model.COLS}

    class Base(LoginRequiredMixin):
        def get_context_data(self, **kw):
            return {**super().get_context_data(**kw), **ctx}

    class L(Base, ListView):
        template_name = "service/list.html"
        def get_queryset(self):
            qs = model.objects.all()
            q = self.request.GET.get("q")
            if q:
                cond = Q()
                for f in model._meta.fields:
                    if f.get_internal_type() in ("CharField", "TextField"):
                        cond |= Q(**{f"{f.name}__icontains": q})
                qs = qs.filter(cond)
            return qs
    L.model = model

    class StyledForm:
        def get_form(self, *a, **k):
            f = super().get_form(*a, **k); style(f); return f

    class C(Base, StyledForm, CreateView):
        template_name = "service/form.html"
        success_url = reverse_lazy(f"{key}_list")
        def form_valid(self, form):
            messages.success(self.request, "Saved."); return super().form_valid(form)
    C.model, C.fields = model, fields

    class U(Base, StyledForm, UpdateView):
        template_name = "service/form.html"
        success_url = reverse_lazy(f"{key}_list")
        def form_valid(self, form):
            messages.success(self.request, "Changes saved."); return super().form_valid(form)
    U.model, U.fields = model, fields

    class D(Base, DeleteView):
        template_name = "service/confirm_delete.html"
        success_url = reverse_lazy(f"{key}_list")
    D.model = model
    return L, C, U, D


@login_required
def dashboard(request):
    return render(request, "service/dashboard.html", {
        "customers": Customer.objects.count(),
        "vehicles": Vehicle.objects.count(),
        "open_services": ServiceRecord.objects.exclude(status="DONE").count(),
        "today_services": ServiceRecord.objects.filter(service_date=date.today()).count(),
        "low_stock": SparePart.objects.filter(stock__lte=F("reorder_level")),
        "recent": ServiceRecord.objects.select_related("vehicle")[:6],
    })


@login_required
def service_detail(request, pk):
    s = get_object_or_404(ServiceRecord.objects.select_related("vehicle__customer"), pk=pk)
    form = PartUsedForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = form.save(commit=False)
        if u.quantity > u.part.stock:
            messages.error(request, f"Only {u.part.stock} of {u.part.name} in stock.")
        else:
            u.service, u.unit_price = s, u.part.price
            u.save()
            u.part.stock -= u.quantity
            u.part.save()
            messages.success(request, "Part added to this service.")
        return redirect("service_detail", pk=pk)
    return render(request, "service/service_detail.html", {"s": s, "form": form})


@login_required
def remove_part(request, pk):
    u = get_object_or_404(PartUsed, pk=pk)
    sid = u.service_id
    if request.method == "POST":
        u.part.stock += u.quantity
        u.part.save()
        u.delete()
    return redirect("service_detail", pk=sid)


@login_required
def invoice(request, pk):
    s = get_object_or_404(ServiceRecord, pk=pk)
    inv, _ = Invoice.objects.get_or_create(service=s)
    if request.method == "POST":
        inv.paid = not inv.paid
        inv.save()
        return redirect("invoice", pk=pk)
    return render(request, "service/invoice.html", {"inv": inv, "s": s})


@login_required
def reports(request):
    return render(request, "service/reports.html", {
        "by_status": ServiceRecord.objects.values("status").annotate(n=Count("id")),
        "monthly": ServiceRecord.objects.annotate(m=TruncMonth("service_date")).values("m").annotate(n=Count("id")).order_by("-m")[:6],
        "revenue": sum((i.total for i in Invoice.objects.filter(paid=True)), 0),
        "unpaid": sum((i.total for i in Invoice.objects.filter(paid=False)), 0),
        "low_stock": SparePart.objects.filter(stock__lte=F("reorder_level")),
        "top_customers": Customer.objects.annotate(n=Count("vehicles__services")).order_by("-n")[:5],
    })

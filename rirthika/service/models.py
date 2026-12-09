from decimal import Decimal
from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    COLS = ["Name", "Phone", "Address"]
    class Meta: ordering = ["name"]
    def __str__(self): return f"{self.name} ({self.phone})"
    @property
    def row(self): return [self.name, self.phone, self.address[:40]]


class Vehicle(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="vehicles")
    reg_no = models.CharField("Registration number", max_length=20, unique=True)
    make_model = models.CharField("Make & model", max_length=100)
    year = models.PositiveIntegerField(null=True, blank=True)
    COLS = ["Reg no", "Make & model", "Owner"]
    class Meta: ordering = ["reg_no"]
    def __str__(self): return f"{self.reg_no} - {self.make_model}"
    @property
    def row(self): return [self.reg_no, self.make_model, self.customer.name]


class SparePart(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=9, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=5)
    COLS = ["Part", "Price (Rs)", "In stock"]
    class Meta: ordering = ["name"]
    def __str__(self): return self.name
    @property
    def row(self): return [self.name, self.price, self.stock]


class ServiceRecord(models.Model):
    STATUS = [("PENDING", "Pending"), ("PROGRESS", "In progress"), ("DONE", "Completed")]
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="services")
    service_date = models.DateField()
    description = models.TextField("Work to be done")
    labour_charge = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS, default="PENDING")
    COLS = ["Vehicle", "Date", "Status", "Labour (Rs)"]
    class Meta: ordering = ["-service_date", "-id"]
    def __str__(self): return f"Service #{self.pk} - {self.vehicle.reg_no}"
    @property
    def row(self): return [self.vehicle.reg_no, self.service_date, self.get_status_display(), self.labour_charge]
    @property
    def parts_total(self):
        return sum((u.line_total for u in self.parts_used.all()), Decimal("0"))


class PartUsed(models.Model):
    service = models.ForeignKey(ServiceRecord, on_delete=models.CASCADE, related_name="parts_used")
    part = models.ForeignKey(SparePart, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=9, decimal_places=2)
    @property
    def line_total(self): return self.unit_price * self.quantity


class Invoice(models.Model):
    service = models.OneToOneField(ServiceRecord, on_delete=models.CASCADE, related_name="invoice")
    created = models.DateTimeField(auto_now_add=True)
    tax_percent = models.DecimalField(max_digits=4, decimal_places=1, default=18)
    paid = models.BooleanField(default=False)
    @property
    def subtotal(self): return self.service.labour_charge + self.service.parts_total
    @property
    def tax(self): return (self.subtotal * self.tax_percent / 100).quantize(Decimal("0.01"))
    @property
    def total(self): return self.subtotal + self.tax
    def __str__(self): return f"INV-{self.pk:04d}"

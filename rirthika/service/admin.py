from django.contrib import admin
from .models import Customer, Vehicle, SparePart, ServiceRecord, PartUsed, Invoice
for m in (Customer, Vehicle, SparePart, ServiceRecord, PartUsed, Invoice):
    admin.site.register(m)

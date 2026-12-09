from django.contrib.auth import views as auth
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", auth.LoginView.as_view(), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("services/<int:pk>/", views.service_detail, name="service_detail"),
    path("services/<int:pk>/invoice/", views.invoice, name="invoice"),
    path("parts-used/<int:pk>/remove/", views.remove_part, name="remove_part"),
    path("reports/", views.reports, name="reports"),
]
for key in views.REGISTRY:
    L, C, U, D = views.crud(key)
    urlpatterns += [
        path(f"{key}/", L.as_view(), name=f"{key}_list"),
        path(f"{key}/add/", C.as_view(), name=f"{key}_add"),
        path(f"{key}/<int:pk>/edit/", U.as_view(), name=f"{key}_edit"),
        path(f"{key}/<int:pk>/delete/", D.as_view(), name=f"{key}_delete"),
    ]

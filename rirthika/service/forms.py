from django import forms
from .models import PartUsed


def style(form):
    for f in form.fields.values():
        if isinstance(f, forms.DateField):
            f.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
        w = f.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "form-check-input"
        elif isinstance(w, forms.Select):
            w.attrs["class"] = "form-select"
        else:
            w.attrs["class"] = "form-control"
            if isinstance(w, forms.Textarea): w.attrs["rows"] = 3


class PartUsedForm(forms.ModelForm):
    class Meta:
        model = PartUsed
        fields = ["part", "quantity"]
    def __init__(self, *a, **k):
        super().__init__(*a, **k); style(self)

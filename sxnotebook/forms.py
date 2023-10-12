from django import forms

from screenx.forms import ModelField

from .models import RecordVersion, Record


class RecordForm(forms.ModelForm):
    class Meta:
        model = RecordVersion
        fields = ["label", "text"]

    record = ModelField(
        Record.objects.all(), widget=forms.HiddenInput(), required=False
    )

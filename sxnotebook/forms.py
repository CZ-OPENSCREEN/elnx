from django import forms

from screenx.models import ModelField

from .models import RecordVersion, Record


class RecordForm(forms.ModelForm):
    class Meta:
        model = RecordVersion
        fileds = ["label", "text"]

    record = ModelField(
        Record.objects.all(), widget=forms.HiddenInput(), required=False
    )

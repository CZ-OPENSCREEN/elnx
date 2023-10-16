from django import forms

from screenx.forms import ModelField

from .models import RecordVersion, Record


class RecordForm(forms.ModelForm):
    class Meta:
        model = RecordVersion
        fields = ["label", "text"]

    def __init__(self, *args, concept=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.concept = concept
        if concept:
            for f in ["label", "text"]:
                self.fields[f].required = False

    def clean(self):
        self.instance.concept = self.concept

    record = ModelField(
        Record.objects.all(), widget=forms.HiddenInput(), required=False
    )

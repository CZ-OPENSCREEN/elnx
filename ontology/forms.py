import json
from collections import defaultdict

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError


class OntologySelect(forms.Widget):
    pass


class OntologyField(forms.Field):

    widget = OntologySelect

    def __init__(
        self, ontology, name, *args, subset=None, max_values=None,
        group=None, service=False, children_of=None, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.name = name
        self.ontology = ontology
        self.ontology_label = None
        self.service = service
        if not service:
            if (
                hasattr(settings, "ONTOLOGIES")
                and ontology in settings.ONTOLOGIES
            ):
                self.ontology_label = settings.ONTOLOGIES[ontology]["label"]
        self.subset = subset
        self.max_values = max_values
        self.group = group
        self.children_of = children_of

    def prepare_value(self, value):
        return json.dumps(value)

    def to_python(self, value):
        if isinstance(value, str):
            return json.loads(value)
        else:
            return []

    def validate(self, value):
        if value is False:
            pass
        elif self.required and not value:
            raise ValidationError(self.error_messages['required'], code='required')
        elif isinstance(value, list):
            for val in value:
                if "label" not in val:
                    raise ValidationError(f"Missing term label: {val}")
                if "value" not in val and not val.get("custom"):
                    raise ValidationError(f"Missing term value: {val}")
        else:
            raise ValidationError("Invalid value for ontology field")

    def has_changed(self, init_value, data_value):
        return super().has_changed(init_value or [], data_value)

    def serialize_field(self):
        cho = None
        if self.children_of:
            cho = [ch.split("|")[0] for ch in self.children_of]
        return {
            "ontology": self.ontology.split(","),
            "ontologyLabel": self.ontology_label,
            "subset": self.subset or cho,
            "maxValues": self.max_values,
            "group": self.group,
            "service": self.service,
            # "children_of": cho,
            "multiple": True,
        }


class OntologyModelForm(forms.ModelForm):

    parameter_model = None
    parameter_field = None
    parameter_prefix = "parameter_"

    def __init__(self, data=None, files=None, **kwargs):
        instance = kwargs.get("instance")
        if instance:
            params = defaultdict(list)
            for name, iri, lbl, ont, sf in instance.parameters.all().values_list(
                "name", "iri", "label", "ontology", "short_form"
            ):
                sp = {
                    "value": iri,
                    "label": lbl,
                    "ontology": ont,
                    "short_form": sf,
                }
                if iri is None:
                    sp["custom"] = True
                params[name].append(sp)

            init = kwargs.get("initial") or {}
            for n, vals in params.items():
                init[f"{self.parameter_prefix}{n.replace(' ', '_')}"] = vals

            # set 'Not applicable' for empty required fields
            for fn, f in self.base_fields.items():
                if isinstance(f, OntologyField) and f.required and not init.get(fn):
                    init[fn] = False

            kwargs["initial"] = init
            # print(init)
        super().__init__(data, files, **kwargs)

    def _save_parameters(self):
        assert self.parameter_model is not None
        current_parameters = defaultdict(list)
        for cp in self.instance.parameters.all():
            current_parameters[cp.name].append(cp)

        for n, f in self.fields.items():
            if not isinstance(f, OntologyField):
                continue
            new = self.cleaned_data.get(n, [])
            if new is False:
                for cp in current_parameters[f.name]:
                    cp.delete()
                continue
            new_iriset = set([p['value'] or p['label'] for p in new])
            new_map = {p['value'] or p['label']: p for p in new}
            current = current_parameters[f.name]
            current_iriset = set([p.iri or p.label for p in current])
            current_map = {p.iri or p.label: p for p in current}

            for to_del in current_iriset - new_iriset:
                current_map[to_del].delete()

            for to_create in new_iriset - current_iriset:
                p = new_map[to_create]
                self.parameter_model(
                    name=f.name,
                    ontology=p.get("ontology") or (
                        f.ontology if isinstance(f.ontology, str) else None
                    ),
                    iri=p["value"],
                    label=p["label"],
                    group=f.group or "",
                    short_form=p.get("short_form", ""),
                    **{
                        self.parameter_field: self.instance
                    }
                ).save()

    def _save_parameters_m2m(self):
        self._orign_save_m2m()
        self._save_parameters()

    def save(self, commit=True):
        res = super().save(commit)
        if commit:
            self._save_parameters()
        else:
            self._orign_save_m2m = self.save_m2m
            self.save_m2m = self._save_parameters_m2m
        return res

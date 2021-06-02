from django.db import models

class ScreenxModel(models.Model):

    class Meta:
        abstract = True

    editable_fields = []

    def as_json(self, follow_fk=True):
        res = {}
        labels = {}
        for field in self._meta.fields:
            add = False
            if isinstance(field, models.ForeignKey):
                if follow_fk:
                    fobj = getattr(self, field.name)
                    if hasattr(fobj, "as_json"):
                        add = True
                        res[field.name] = fobj.as_json(False)
            else:
                val = getattr(self, field.name)
                if isinstance(val, (str, int, float, bool)):
                    add = True
                    res[field.name] = val
            if add:
                labels[field.name] = field.verbose_name
            res["_label"] = str(self)
            res["_labels"] = labels
            res["pk"] = self.pk
        return res

    @classmethod
    def from_json(cls, res, follow_fk=False):
        if res.get("pk") or res.get("id"):
            obj = cls.objects.get(pk=res.get("pk", res.get("id")))
        else:
            obj = cls()

        fields = {field.name: field for field in cls._meta.fields}
        for field, value in res.items():
            if field in ("pk", "id"):
                pass
            elif field not in fields:
                pass
            elif isinstance(fields[field], models.ForeignKey):
                pass
            elif field in cls.editable_fields:
                setattr(obj, field, value)
            else:
                pass
        return obj

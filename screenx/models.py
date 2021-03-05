from django.db import models

class ScreenxModel(models.Model):

    class Meta:
        abstract = True

    def as_json(self, follow_fk=True):
        res = {}
        for field in self._meta.fields:
            if isinstance(field, models.ForeignKey):
                if follow_fk:
                    fobj = getattr(self, field.name)
                    if hasattr(fobj, "as_json"):
                        res[field.name] = fobj.as_json(False)
            else:
                val = getattr(self, field.name)
                if isinstance(val, (str, int, float)):
                    res[field.name] = val
            res["_label"] = str(self)
            res["pk"] = self.pk
        return res

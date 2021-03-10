from django.db import models

class ScreenxModel(models.Model):

    class Meta:
        abstract = True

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
                if isinstance(val, (str, int, float)):
                    add = True
                    res[field.name] = val
            if add:
                labels[field.name] = field.verbose_name
            res["_label"] = str(self)
            res["_labels"] = labels
            res["pk"] = self.pk
        return res

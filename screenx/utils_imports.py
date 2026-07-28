import csv


class InsensitiveDictReader(csv.DictReader):
    """This class overrides the csv.fieldnames property, which converts all
    fieldnames without leading and trailing spaces and to lower case."""

    @property
    def fieldnames(self):
        fieldnames = super().fieldnames
        assert fieldnames is not None
        return [field.strip().lower() for field in fieldnames]

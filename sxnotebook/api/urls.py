from . import viewsets


register = [
    ('notebook-record', viewsets.RecordViewSet, 'NotebookRecord'),
]

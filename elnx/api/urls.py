from . import viewsets


register = [
    ('devices', viewsets.DeviceViewSet, 'Device'),
]

from django.urls import path
from screenx.utils.urls import path as ppath

from . import views


app_name = "sxwebauthn"
urlpatterns = [
    # path("devices/", views.DeviceListView.as_view(), name="devices"),
    # path("devices/<int:pk>/delete/", views.DeleteDevice.as_view(), name="delete"),
    path("device", views.Device.as_view(), name="device"),
    path("device/<int:pk>", views.Device.as_view(), name="device"),
    # path("verify/", views.verify, name="verify"),
    # path("verification/", views.Verification.as_view(), name="verification"),
    ppath('register/', views.webauthn_register, name='register'),
    path('authenticate/', views.webauthn_authenticate, name='authenticate'),
    ppath('verify-registration/', views.webauthn_verify_registration, name='verify-registration'),
    path(
        'verify-authentication/', views.webauthn_verify_authentication,
        name='verify-authentication'
    )
]

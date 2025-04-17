from django.urls import path

from . import views


app_name = "sxwebauthn"
urlpatterns = [
    path("devices/", views.DeviceListView.as_view(), name="devices"),
    path("devices/<int:pk>/delete/", views.DeleteDevice.as_view(), name="delete"),
    path("verify/", views.verify, name="verify"),
    path("verification/", views.Verification.as_view(), name="verification"),
    path('register/', views.webauthn_register, name='register'),
    path('authenticate/', views.webauthn_authenticate, name='authenticate'),
    path('verify-registration/', views.webauthn_verify_registration, name='verify_registration'),
    path('verify-authentication/', views.webauthn_verify_authentication, name='verify_authentication')
]
from http import HTTPStatus
import json
from secrets import token_hex
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import login
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
# from django.urls import reverse_lazy
from django.views import View
# from django.views.generic.edit import DeleteView
# from django.views.generic.list import ListView

import webauthn
from webauthn.helpers import (
    generate_challenge, options_to_json, bytes_to_base64url, base64url_to_bytes
)
from webauthn import verify_authentication_response, verify_registration_response
from webauthn.helpers.structs import AuthenticationCredential

from .models import WebAuthDevice

User = get_user_model()

class Device(View):

    def get(self, req):
        res = []
        for pk, name, created in WebAuthDevice.objects.filter(user=req.user).values_list(
            "pk", "name", "created_at"
        ):
            res.append({
                "name": name,
                "created": created.isoformat(),
                "id": pk,
            })
        return JsonResponse({
            "devices": res,
            "currentDeviceId": req.session.get("webauth_device_id"),
        })

    def delete(self, req, pk=None):
        WebAuthDevice.objects.filter(user=req.user, pk=pk).delete()
        return JsonResponse({"status": True})


# class DeviceListView(ListView, LoginRequiredMixin):
#     model = WebAuthDevice

#     def get_queryset(self):
#         qs = super().get_queryset()
#         qs = qs.filter(user=self.request.user)
#         return qs


# class DeleteDevice(DeleteView):
#     model = WebAuthDevice
#     success_url = reverse_lazy("profile")

#     def get_queryset(self):
#         qs = super().get_queryset()
#         qs = qs.filter(user=self.request.user)
#         return qs


@login_required
def verify(request):
    return render(request, "sxwebauthn/webauthdevice_verify.html")


class Verification(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        challenge = token_hex()
        request.session["webauth_challenge"] = challenge

        credential_ids = WebAuthDevice.objects.filter(user=request.user).values_list(
            "credential_id", flat=True
        )

        return JsonResponse(
            {
                "publicKey": {
                    "challenge": challenge,
                    "allowCredentials": [
                        {
                            "id": credential_id.hex(),
                            "type": "public-key",
                            "transports": [
                                "usb",
                                "ble",
                                "nfc",
                            ],
                        }
                        for credential_id in credential_ids
                    ],
                    "timeout": 60000,
                },
            }
        )

    def post(self, request, *args, **kwargs):
        challenge = bytes.fromhex(request.session.pop("webauth_challenge"))

        credential = AuthenticationCredential.parse_raw(request.body.decode())
        device = WebAuthDevice.objects.get(credential_id=credential.raw_id)

        verification = verify_authentication_response(
            credential=credential,
            expected_challenge=challenge,
            expected_rp_id=settings.WEBAUTH_RP_ID,
            expected_origin=settings.WEBAUTH_ORIGIN,
            credential_public_key=bytes(device.public_key),
            credential_current_sign_count=device.sign_count,
            require_user_verification=False,
        )

        device.sign_count = verification.new_sign_count
        device.save()

        request.session["webauth_device_id"] = device.id

        return HttpResponse()

def webauthn_register(request):
    challenge = generate_challenge()
    registration_options = json.loads(
        options_to_json(webauthn.generate_registration_options(
            rp_id=settings.WEBAUTHN_RP_ID,
            rp_name=settings.WEBAUTHN_RP_NAME,
            user_id=str(request.user.id).encode("utf8"),
            user_name=request.user.username,
            user_display_name=request.user.fullname,
            challenge=challenge
        ))
    )
    request.session["challenge"] = registration_options["challenge"]
    return JsonResponse(registration_options)

def webauthn_verify_registration(request):
    response = json.loads(request.POST["attestationResponse"])
    deviceName = request.POST["deviceName"]
    # response["response"] = json.loads(request.POST["response"])
    challenge = request.session['challenge'].encode()

    # credential = AuthenticationCredential.parse_raw(request.body.decode())
    verification = verify_registration_response(
        credential=response,
        expected_challenge=challenge,
        expected_rp_id=settings.WEBAUTHN_RP_ID,
        expected_origin=settings.WEBAUTHN_ORIGIN,
        require_user_verification=False,
    )
    device = WebAuthDevice.objects.create(
        user=request.user,
        name=deviceName,
        credential_id=verification.credential_id,
        public_key=verification.credential_public_key,
        format=verification.fmt,
        type=verification.credential_type,
        sign_count=verification.sign_count,
    )
    request.session["webauth_device_id"] = device.id
    return JsonResponse({'status': True})

    # verification = webauthn.verify_registration_response(
    #     expected_rp_id=settings.WEBAUTHN_RP_ID,
    #     credential=response,
    #     expected_challenge=challenge,
    #     expected_origin=settings.WEBAUTHN_ORIGIN
    # )
    # if verification.user_verified:
    #     # Save the credential information
    #     verification_dict = {
    #         "credential_id": bytes_to_base64url(verification.credential_id),
    #         "credential_public_key": bytes_to_base64url(verification.credential_public_key),
    #         "aaguid": "",
    #         'credential_backed_up': "",
    #         'sign_count': 0,
    #         'credential_device_type': "",
    #         'attestation_object': "",
    #         'fmt': "",
    #         'credential_type': ""
    #     }
    #     request.user.settings["settings"]["webauthn"] = verification_dict
    #     request.user.save()
    #     return JsonResponse({'status': 'success'})
    # else:
    #     return JsonResponse({'status': 'failure'}, status=400)


def get_device_by_raw_id(raw_id):
    return WebAuthDevice.objects.get(credential_id=base64url_to_bytes(raw_id))


def webauthn_authenticate(request):
    challenge = generate_challenge()
    request.session["challenge"] = bytes_to_base64url(challenge)
    authentication_options = webauthn.generate_authentication_options(
        rp_id=settings.WEBAUTHN_RP_ID,
        challenge=challenge,
    )
    return JsonResponse(json.loads(options_to_json(authentication_options)))


def webauthn_verify_authentication(request):
    response = json.loads(request.POST["credential"])
    challenge = request.session['challenge'].encode()
    raw_id = response["rawId"]
    try:
        device = get_device_by_raw_id(raw_id)
    except WebAuthDevice.DoesNotExist:
        return JsonResponse({'status': False, 'message': 'Invalid credentials'}, status=400)
    credential_public_key = device.public_key
    sign_count = device.sign_count
    verification = webauthn.verify_authentication_response(
        credential=response,
        expected_challenge=challenge,
        expected_rp_id=settings.WEBAUTHN_RP_ID,
        expected_origin=settings.WEBAUTHN_ORIGIN,
        credential_current_sign_count=sign_count,
        credential_public_key=bytes(credential_public_key)
    )
    # credential: Union[str, dict, AuthenticationCredential],
    # expected_challenge: bytes,
    # expected_rp_id: str,
    # expected_origin: Union[str, List[str]],
    # credential_public_key: bytes,
    # credential_current_sign_count: int,
    # require_user_verification: bool = False,
    if verification:
        login(request, device.user, backend=settings.AUTHENTICATION_BACKENDS[0])
        request.session["webauth_device_id"] = device.id
        return JsonResponse({'status': True})
    else:
        return JsonResponse({'status': False, 'message': 'Invalid credentials'}, status=400)

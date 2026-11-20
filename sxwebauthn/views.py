import json
from django.conf import settings
from django.contrib.auth import login
from django.http import JsonResponse
from django.views import View

import webauthn
from webauthn.helpers import (
    generate_challenge, options_to_json, bytes_to_base64url, base64url_to_bytes
)
from webauthn import verify_registration_response

from .models import WebAuthDevice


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
    challenge = request.session['challenge'].encode()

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
    if verification:
        login(request, device.user, backend=settings.AUTHENTICATION_BACKENDS[0])
        request.session["webauth_device_id"] = device.id
        return JsonResponse({'status': True})
    else:
        return JsonResponse({'status': False, 'message': 'Invalid credentials'}, status=400)

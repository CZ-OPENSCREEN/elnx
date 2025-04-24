import axios from 'axios';
import { Cookies } from 'quasar';

export async function startRegistration() {
  const response = await axios.get('/webauthn/register/');
  return response.data;
}

export async function completeRegistration(attestationResponse, deviceName="DEVICE") {
  const csrfToken = Cookies.get("csrftoken")
  const fd = new FormData();
  fd.set("csrfmiddlewaretoken", csrfToken);
  fd.set("attestationResponse", attestationResponse);
  fd.set("deviceName", deviceName);
  const response = await axios.post('/webauthn/verify-registration/', fd);
  return response.data;
}

export async function startAuthentication() {
  const response = await axios.get('/webauthn/authenticate/');
  return response.data;
}

export async function completeAuthentication(credential) {
  const csrfToken = Cookies.get("csrftoken")
  const fd = new FormData();
  fd.set("csrfmiddlewaretoken", csrfToken);
  fd.set("credential", credential);
  const response = await axios.post('/webauthn/verify-authentication/', fd);
  return response.data;
}

export async function authenticate() {
      const options = JSON.parse(await startAuthentication());
      const enc = new TextEncoder();
      options.challenge = enc.encode(options.challenge);

      const credential = await navigator.credentials.get({ publicKey: options });
      const res = await completeAuthentication(JSON.stringify(credential));
      return res.status;
}
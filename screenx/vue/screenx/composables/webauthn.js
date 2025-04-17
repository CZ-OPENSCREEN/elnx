import axios from 'axios';
import { Cookies } from 'quasar';

export async function startRegistration() {
  const response = await axios.get('/webauthn/register/');
  return response.data;
}

export async function completeRegistration(attestationResponse) {
  const csrfToken = Cookies.get("csrftoken")
  const response = await axios.post('/webauthn/verify-registration/', attestationResponse, {headers: {"HTTP_X_CSRFToken": csrfToken}});
  return response.data;
}

export async function startAuthentication() {
  const response = await axios.get('/webauthn/authenticate/');
  return response.data;
}

export async function completeAuthentication(credential) {
  const csrfToken = Cookies.get("csrftoken")
  const response = await axios.post('/webauthn/verify-authentication/', credential, {headers: {"HTTP_X_CSRFToken": csrfToken}});
  return response.data;
}
import axios from 'axios';
import {Cookies} from 'quasar';
import {urls} from "@screenx/core/utils.js";

export async function startRegistration() {
  return (await axios.get(await urls('sxwebauthn:register'))).data;
}

export async function completeRegistration(attestationResponse, deviceName="DEVICE") {
  const fd = new FormData();
  fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
  fd.set("attestationResponse", attestationResponse);
  fd.set("deviceName", deviceName);
  const response = await axios.post(await urls('sxwebauthn:verify-registration'), fd);
  return response.data;
}

export async function startAuthentication() {
  return (await axios.get(await urls('sxwebauthn:authenticate'))).data;
}

export async function completeAuthentication(credential) {
  const fd = new FormData();
  fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
  fd.set("credential", credential);
  const response = await axios.post(await urls('sxwebauthn:verify-authentication'), fd);
  return response.data;
}

export async function authenticate() {
    const options = await startAuthentication();
    const enc = new TextEncoder();
    options.challenge = enc.encode(options.challenge);

    try{
        const credential = await navigator.credentials.get({ publicKey: options });
        return await completeAuthentication(JSON.stringify(credential));
    }
    catch(e){
        if(e?.response?.data){
            return e.response.data;
        }
        else{
            return {status: false, message: e.message.split(".")[0]};
        }
    }
}
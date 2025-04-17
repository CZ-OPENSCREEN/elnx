<template>
  <div>
    <h1>Register Your Device</h1>
    <button @click="register">Register</button>
  </div>
</template>

<script>
import { startRegistration, completeRegistration } from '../../composables/webauthn';

import qs from "qs";
export default {
  methods: {
    async register() {
      try {
        // Step 1: Get registration options from the server
        const options = JSON.parse(await startRegistration());
        const enc = new TextEncoder();
        options.challenge = enc.encode(options.challenge);
        options.user.id = enc.encode(options.user.id);
        // Step 2: Start WebAuthn registration
        const credential = await navigator.credentials.create({
          publicKey: options,
        });

        // Step 3: Send the response to the server for verification
        /*const attestationResponse = JSON.stringify({
          id: credential.id,
          rawId: Array.from(new Uint8Array(credential.rawId)),
          type: credential.type,
          response: {
            clientDataJSON: Array.from(new Uint8Array(credential.response.clientDataJSON)),
            attestationObject: Array.from(new Uint8Array(credential.response.attestationObject)),
          },
        });*/

        const result = await completeRegistration(JSON.stringify(credential));
        if (result.status === 'success') {
          alert('Registration successful!');
        } else {
          alert('Registration failed.');
        }
      } catch (error) {
        console.error('Registration error:', error);
        alert('An error occurred during registration.');
      }
    },
  },
};
</script>
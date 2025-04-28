<template>
  <div>
      <div v-if="!isRegisteredDevice">
        <q-input v-model="deviceName" label="Device name" />
        <button type="button" @click="register">Register</button>
      </div>
      <div v-for="device in devices" :key="device.id">
        <span v-if="this_device_id==device.id">This device</span> {{ device.name }} <button @click="removeDevice(device.id)">Remove device</button>
      </div>
  </div>
</template>

<script>
import { startRegistration, completeRegistration } from '../composables/webauthn';
import {ref, toRefs, computed} from 'vue';
import qs from "qs";
export default {
  props: {
    devices: {
      type: Object,
      default: []
    },
    this_device_id: {
      type: Number
    }
  },
  setup(props){
    const {devices, this_device_id} = toRefs(props);
    const isRegisteredDevice = computed(() => {
       return devices.value.map((d) => d.id).includes(this_device_id.value);
    })

    const deviceName = ref("");

    function removeDevice(id) {
      window.location.href = `/webauthn/devices/${id}/delete/`;
    }

    return {isRegisteredDevice, removeDevice, deviceName}
  },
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
        const result = await completeRegistration(JSON.stringify(credential), this.deviceName);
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

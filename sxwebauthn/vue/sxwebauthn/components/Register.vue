<template>
  <div>
      <div v-if="!isRegisteredDevice">
        <q-input v-model="deviceName" label="Device name" @keydown.enter.prevent="register" placeholder="Write a name where the passkey will be stored and press ENTER e.g. Google password manager, iCloud or Windows Hello" />
        <!-- <button type="button" @click="register">Register</button> -->
      </div>
      <q-list>
          <q-item v-for="device in devices" :key="device.id">
              <q-item-section>
                <q-item-label>
                    {{device.name}}
                </q-item-label>
                <q-item-label caption>
                   Registered on {{new Date(device.created).toLocaleDateString()}}
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                  <q-btn @click="removeDevice(device.id, device.name)" flat icon="sym_o_delete"></q-btn>
              </q-item-section>
          </q-item>
      </q-list>
      <!-- <div v-for="device in devices" :key="device.id">
        <span v-if="thisDeviceId==device.id">This device</span> {{ device.name }} <button @click="removeDevice(device.id)">Remove device</button>
      </div> -->
  </div>
</template>

<script>
import {ref, toRefs, computed} from 'vue';
import {Cookies, Notify, Dialog} from "quasar";
import axios from "axios";
import { startRegistration, completeRegistration } from '../composables/webauthn';
import {urls} from "@screenx/core/utils.js";
import qs from "qs";
export default {
  // props: {
  //   devices: {
  //     type: Object,
  //     default: []
  //   },
  //   thisDeviceId: {
  //     type: Number
  //   }
  // },
  setup(props){
    // const {devices, thisDeviceId} = toRefs(props);
    const devices = ref([]);
    const thisDeviceId = ref(null);
    const isRegisteredDevice = computed(() => {
       return devices.value.map((d) => d.id).includes(thisDeviceId.value);
    });

    async function getData(){
        const res = (await axios.get(await urls("sxwebauthn:device"))).data;
        devices.value = res.devices;
        thisDeviceId.value = res.currentDeviceId;
    }

    getData();
    const deviceName = ref("");

    async function removeDevice(id, name) {
        Dialog.create({
            title: "Confirm delete registered device",
            message: `Do you really wish to remove webauthn registered device ${name}`,
            cancel: true,
        }).onOk(async function(){
            const res = await axios.delete(await urls("sxwebauthn:device", [id]), {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            });
            Notify.create({
                message: "Device deleted",
                type: "positive",
            });
            getData();
        });
    }

    async function register() {
        try {
            // Step 1: Get registration options from the server
            const options = await startRegistration();
            const enc = new TextEncoder();
            options.challenge = enc.encode(options.challenge);
            options.user.id = enc.encode(options.user.id);
            // Step 2: Start WebAuthn registration
            if(!navigator?.credentials?.create){
                Notify.create({
                    message: "Your browser is not compatible with WebAuthn",
                    type: "warning",
                });
                return;
            }
            const credential = await navigator.credentials.create({
                publicKey: options,
            });
            if(!credential.id){
                Notify.create({
                    message: "Your OS is not compatible with WebAuthn it this moment",
                    type: "warning",
                });
                return;
            }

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
            const result = await completeRegistration(
                JSON.stringify(credential),
                deviceName.value
            );
            if (result.status) {
              // alert('Registration successful!');
                Notify.create({
                    message: "Registration successful!",
                    type: "positive",
                });
                getData();
            } else {
              // alert('Registration failed.');
                Notify.create({
                    message: "Registration failed.",
                    type: "negative",
                });
            }
            } catch (error) {
                Notify.create({
                    message: "An error occurred during registration.",
                    type: "negative",
                });
                console.error('Registration error:', error);
            // alert('An error occurred during registration.');
        }
    }

    return {isRegisteredDevice, removeDevice, deviceName, register, devices, thisDeviceId}
  },
};
</script>

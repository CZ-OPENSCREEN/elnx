<template>
  <q-btn @click="authenticate">Authenticate</q-btn>
</template>

<script>
import {startAuthentication, completeAuthentication} from '../composables/webauthn';

export default {
  methods: {
    async authenticate() {
      const options = JSON.parse(await startAuthentication());
      const enc = new TextEncoder();
      options.challenge = enc.encode(options.challenge);

      const credential = await navigator.credentials.get({ publicKey: options });
      const res = await completeAuthentication(JSON.stringify(credential));
      if(res.status){
          setTimeout(()=>{
              if(window.location.search.startsWith("?next=")){
                  window.location = window.location.search.substr(6) + window.location.hash;
              }
              else if(this.defaultRedirect){
                  window.location = this.defaultRedirect;
              }
              else{
                  window.location.reload();
              }
          }, 500);
      }
    }
  }
}
</script>

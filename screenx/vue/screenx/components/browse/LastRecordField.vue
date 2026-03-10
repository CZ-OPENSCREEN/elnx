<template>
    <q-td :props="props" style="white-space: normal;">
      {{ props.row.last_record?.done_by }}
    </q-td>
</template>

<script>
import {urls} from '@screenx/core/utils.js';
import {ref} from 'vue';
export default {
  props: {
      props: Object,
      filter: String,
  },
  //emits: ["addFilter"],
  setup() {
      /*const samplesolidUrl = ref("");
      urls("samplesolid:browse").then(
          (url) => {
              samplesolidUrl.value = url;
          }
      )
      return {
          samplesolidUrl
      }*/
    }
}
</script>
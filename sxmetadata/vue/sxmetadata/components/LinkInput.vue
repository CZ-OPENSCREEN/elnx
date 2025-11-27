<script>
import {ref, toRefs, computed} from "vue";

export default {
  name: "LinkInput",
  props: {
    modelValue: {},
    "onUpdate:modelValue": Function,
  },
  components: {
  },
  setup(props, { emit }) {

  }
}
</script>

<template>
  <q-input dense v-model="modelValue.label" label="Label"></q-input>
  <q-input dense v-model="modelValue.url" type="url" label="URL"></q-input>
</template>

<style scoped>

</style>
<script>
import {computed, ref, toRefs} from 'vue';

export default {
  name: "TextWithUrl",
  props: {
    modelValue: {
      type: String
    }
  },
  setup(props, { emit }) {
    const {modelValue} = toRefs(props);

    const urlRegex = /(https?:\/\/[^\s]+)/g;

    const text = computed(() => {
      return modelValue.value.replace(urlRegex, (url) => {
        return `<a href="${url}" target="_blank">${url}</a>`;
      });

    });
    return {text}
  }
}
</script>

<template>
  <span v-html="text">

  </span>
</template>

<style scoped>

</style>
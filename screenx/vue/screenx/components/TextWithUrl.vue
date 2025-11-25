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

    const fragments = computed(() => {
      const result = []
      let lastIndex = 0
      const str = modelValue.value
      for (const match of str.matchAll(urlRegex)) {
        if (match.index != lastIndex) {
          result.push({text: str.substring(lastIndex, match.index)})
        }
        result.push({
          type: "link",
          href: match[0],
          text: match[0]
        })
        lastIndex = match.index + match[0].length
      }
      result.push({text: str.substring(lastIndex)})
      return result
    })
    const text = computed(() => {
      return modelValue.value.replace(urlRegex, (url) => {
        return `<a href="${url}" target="_blank">${url}</a>`;
      });
    });
    return {fragments, text}
  }
}
</script>

<template>
  <span>
    <template v-for="fr in fragments">
      <a v-if="fr.type == 'link'" :href="fr.href">{{fr.text}}</a>
      <template v-else>{{fr.text}}</template>
    </template>
  </span>
</template>

<style scoped>

</style>

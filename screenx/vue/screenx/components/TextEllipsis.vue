<template>
  <span
    :class="{ 'cursor-pointer': val != value }"
    @click="truncated && unfoldable ? (full = !full) : ''"
  >
    <template v-if="full">
      {{ value }}
    </template>
    <template v-else>
      {{ val }}
      <q-tooltip class="fs-08" v-if="tooltip && truncated">
        {{ value }}
      </q-tooltip>
    </template>
  </span>
</template>

<script>
import { defineComponent, toRef, ref, watch } from "vue";

export default defineComponent({
  name: "TextEllipsis",
  props: {
    value: {
      type: String,
    },
    maxLength: {
      type: Number,
      default: 9999,
    },
    unfoldable: {
      type: Boolean,
      default: true,
    },
    tooltip: {
      type: Boolean,
      default: true,
    },
  },
  setup(props) {
    const value = toRef(props, "value");
    const truncated = ref(false);
    const val = ref(value.value);
    const full = ref(false);
    let result;

    function updateVal() {
      result = value.value;
      if (value.value != undefined) {
        const maxLength = toRef(props, "maxLength");

        if (result !== null && result.length > maxLength.value + 3) {
          result = result.slice(0, maxLength.value - 1) + "...";
          truncated.value = true;
        }
      } else {
        result = "";
      }

      val.value = result;
    }

    updateVal();

    watch(value, (newValue) => {
      updateVal();
    });

    return {
      val,
      truncated,
      full,
    };
  },
});
</script>

<script>
import {ref, toRefs, computed} from "vue";

export default {
    name: "LinkInput",
    props: {
        modelValue: {},
        "onUpdate:modelValue": Function,
    },
    setup(props, { emit }) {
        const {modelValue} = toRefs(props);
        function update(val, f){
            const uv = {...modelValue.value};
            uv[f] = val;
            emit("update:modelValue", uv);
        }

        return {
            update
        }

    }
}
</script>

<template>
  <q-input v-bind="$attrs" :model-value="modelValue.label" @update:model-value="update($event, 'label')" label="Label"></q-input>
  <q-input v-bind="$attrs" :model-value="modelValue.url" @update:model-value="update($event, 'url')" type="url" label="URL"></q-input>
</template>

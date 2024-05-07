<template>
    <q-toggle ref="toggle" :model-value="modelValue" :disable="disable" @update:model-value="updateModelValue">
        <input v-if="!disable" type="hidden" :name="name" :value="modelValue ? 1 : 0">
    </q-toggle>
</template>

<script>
    import {ref, toRefs} from "vue";

    export default {
        props: ["name", "modelValue", "disable", "onUpdate:modelValue"],
        setup(props){
            const toggle = ref(null);
            const {"onUpdate:modelValue": updateModelValue} = toRefs(props);
            return {
                toggle, updateModelValue
            }
        }
    }
</script>
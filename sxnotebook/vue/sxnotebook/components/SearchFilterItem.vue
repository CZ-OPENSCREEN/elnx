<template>
    <q-checkbox :model-value="modelValue.has(val)"
                dense
                @update:model-value="toggle">
        <span class="ellipsis" style="max-width: 160px;">{{label}}</span>
        <q-badge color="grey-5" text-color="grey-8" class="q-ml-xs">{{count}}</q-badge>
    </q-checkbox>
</template>

<script setup>
const props = defineProps({
    modelValue: Set,
    val: [String, Number],
    label: String,
    count: Number,
})

const emit = defineEmits(['update:modelValue', 'change'])

function toggle(checked) {
    const newVal = new Set(props.modelValue)
    checked ? newVal.add(props.val) : newVal.delete(props.val)
    emit('update:modelValue', newVal)
    emit('change')
}
</script>

<template>
    <q-checkbox class="search-result-checkbox full-width" :model-value="modelValue.has(val)"
        dense
        @update:model-value="toggle"
    >
        <div class="flex justify-between items-center grid-gap-05 full-width">
            <span class="ellipsis" style="max-width: 160px;">{{label}}</span>
            <q-badge color="primary" text-color="white" class="fw-600 q-ml-xs">{{count}}</q-badge>
        </div>
    </q-checkbox>
</template>

<style>
    .search-result-checkbox .q-checkbox__label{
        width: 100%;
    }
</style>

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

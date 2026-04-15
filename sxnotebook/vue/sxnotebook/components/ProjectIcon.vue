<template>
    <img :src="iconSrc" alt="" :style="{width: size, height: size}" class="project-icon" />
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
    dark: { type: Boolean, default: true },
    size: { type: String, default: '14px' }
})

const iconSrc = computed(() => {
    if (props.dark) {
        return require('@screenx/core/assets/img/icons/project_icon_dark.svg')
    }
    return require('@screenx/core/assets/img/icons/project_icon.svg')
})
</script>

<style scoped>
.project-icon {
    vertical-align: middle;
}
</style>

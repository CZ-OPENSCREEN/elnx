<template>
    <img :src="iconSrc" alt="" :style="{width: size, height: size}" class="project-icon" />
</template>

<script setup>
import { computed } from 'vue'
import iconDark from '@screenx/core/assets/img/icons/project_icon_dark.svg';
import icon from '@screenx/core/assets/img/icons/project_icon.svg';

const props = defineProps({
    dark: { type: Boolean, default: true },
    size: { type: String, default: '14px' }
})

const iconSrc = computed(() => {
    if (props.dark) {
        iconDark
    }
    return icon;
})
</script>

<style scoped>
.project-icon {
    vertical-align: middle;
}
</style>

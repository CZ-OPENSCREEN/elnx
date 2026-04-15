<template>
    <div class="q-mb-md">
        <div class="text-subtitle2 text-grey-8 q-mb-sm flex items-center">
            <project-icon v-if="icon === 'project-icon'" class="q-mr-xs" style="width: 16px; height: 16px;" />
            <i v-else :class="[icon, 'q-mr-xs']"></i>
            {{ title }}
        </div>
        <slot />
    </div>
</template>

<script setup>
import ProjectIcon from './ProjectIcon.vue'

defineProps({
    icon: String,
    title: String,
})
</script>

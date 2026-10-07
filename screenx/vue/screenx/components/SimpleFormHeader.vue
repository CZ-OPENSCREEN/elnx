<template>
    <div class="fw-600 fs-15 flex items-center grid-gap-025">
        <img height="24" :src="icon" />
        {{label}}
    </div>
    <div v-if="subLabel">
        {{subLabel}}
    </div>
</template>

<script>
    export default {
        props: ["icon", "label", "subLabel"],
        inheritAttrs: false,
    }
</script>

<template>
    <screenx-template>
        <template #page>

        </template>
    </screenx-template>
</template>

<style scoped>
    .project-notebook + .project-notebook{
        border-top: solid 1px #d2d2d2;
    }
</style>

<script>
    export default {
        components: {
        },
        props: ["permissions"]
    }
</script>

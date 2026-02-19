<template>
    <screenx-template>
        <template #page>
            <import-component v-bind="$attrs"></import-component>
        </template>

    </screenx-template>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    import ImportComponent from "../components/Import.vue";
    export default {
        components: {
            // ScreenxTemplate,
            ImportComponent
        },
    }
</script>
<template>
    <screenx-template>
        <template #page>
            <import-component v-bind="$attrs"></import-component>
        </template>

    </screenx-template>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import ImportComponent from "@screenx/core/components/Import";
    export default {
        components: {
            // ScreenxTemplate,
            ImportComponent
        },
    }
</script>
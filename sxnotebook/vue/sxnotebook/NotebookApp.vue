<template>
    <screenx-template>
        <template #page>
            <notebook v-bind="$attrs"></notebook>
        </template>
    </screenx-template>
</template>

<script>
    import ScreenxTemplate from "/src/ScreenxTemplate";
    
    import Notebook from "./components/Notebook";

    export default {
        components: {Notebook, ScreenxTemplate},
        inheritAttrs: false,
    }
</script>

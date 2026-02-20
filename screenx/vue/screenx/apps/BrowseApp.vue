<template>
    <!-- <browse-app v-bind="$attrs" :BaseTemplate="ScreenxTemplate"></browse-app> -->
    <browse-app v-bind="$attrs"></browse-app>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";

    import BrowseApp from "../components/Browse.vue";

    export default {
        components: {
            BrowseApp
        },
        // setup(){
        //     return {ScreenxTemplate};
        // }
    }
</script>
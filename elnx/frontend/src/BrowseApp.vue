<template>
    <browse-app :BaseTemplate="ElnxTemplate" />
</template>

<script>
    import ElnxTemplate from "./ElnxTemplate";
    import BrowseApp from "@screenx/core/components/Browse";

    export default {
        components: {BrowseApp},
        setup(){
            return {ElnxTemplate};
        }


    }
</script>
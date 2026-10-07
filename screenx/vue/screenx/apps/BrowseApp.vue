<template>
    <!-- <browse-app v-bind="$attrs" :BaseTemplate="ScreenxTemplate"></browse-app> -->
    <browse-app v-if="browseObject" :cfg="cfg" :browse-object="browseObject"></browse-app>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";

    import {shallowRef, toRefs} from "vue";
    import BrowseApp from "../components/Browse.vue";
    import {getInstance as browseClass} from "../config/browse.js";

    export default {
        components: {
            BrowseApp
        },
        props: ["cfg"],
        setup(props){
            const {cfg} = toRefs(props);
            const browseObject = shallowRef(null);
            browseClass(cfg.value).then(v=>browseObject.value=v);

        //     return {ScreenxTemplate};
        //
            return {
                cfg, browseObject
            }
        }
    }
</script>

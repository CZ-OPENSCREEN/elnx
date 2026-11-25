<template>
    <browse-component style="min-height: 700px;" container
        no-hash no-ld-fab
        embedded v-bind="browseData" :browse-object="browseObject"
        v-if="browseData && browseObject"
    />
</template>

<script>
    import {toRefs, ref, provide} from "vue";
    // import axios from "axios";
    import Browse from "@screenx/core/components/Browse.vue";
    import {urls} from "@screenx/core/utils";
    import initData from "@screenx/core/initData";
    import {getInstance as browseClass} from "@screenx/core/config/browse.js";
    export default{
        components: {BrowseComponent: Browse},
        props: {groupId: Number},
        setup(props){
            const {groupId} = toRefs(props);
            provide("groupId", groupId.value);
            const browseData = ref(null);
            const browseObject = ref(null);
            (async function(){

                const pf = {
                    "name": "group",
                    "value": {"value": groupId},
                    "label": "Hide subprojects",
                    "removable": false,
                };
                const res = await initData(await urls("devices:browse"));
                res.cfg.prefilters.push(pf);
                browseData.value = res;
                browseObject.value = await browseClass(res.cfg);
            })()

            return {browseData, browseObject}
        }
    }
</script>

<template>
    <div class="flex column">
        <q-card style="border: solid 2px var(--q-primary);">
            <screenx-uploader v-bind="uploaderCfg" class="full-width"></screenx-uploader>

            <div class="q-pa-sm bg-sx-light-gray flex justify-between">
                <q-btn :loading="submitting" label="Submit" color="accent" size="md" icon="far fa-check-circle" @click="submit()"></q-btn>
            </div>
        </q-card>

        <slot name="results"></slot>

    </div>
</template>

<script>
    import {toRefs, ref} from "vue";
    import ScreenxUploader from "@screenx/core/components/Uploader.vue";
    //import legend from "./activityLegend.yml";

    export default {
        components: {ScreenxUploader},
        props: ["uploaderCfg", "submit", "submitting"],
        // emits: ["setFiles"],
        setup(props, {emit}){
            // const loading = ref(false);
            // async function sbm(){
            //     const {submit} = toRefs(props);
            //     // loading.value = true;
            //     const res = await submit.value();
            //     let files = null;
            //     if(res.files && res.files.activity){
            //         files = res.files.activity || [];
            //     }
            //     emit("setFiles", files);
            //     // loading.value = false;
            // }

            const templates = ["csv", "xlsx"]

            return {
                // loading, sbm,
                templates
            }
        }

    }
</script>
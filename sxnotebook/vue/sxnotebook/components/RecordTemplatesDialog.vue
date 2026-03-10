<template>
    <q-dialog full-width full-height>
        <q-card style="width: clamp(350px, 600px, 90dvw)">
            <dialog-header class="dialog-header-dark">{{ onlyMetadata ? 'Select metadata template' : 'Record templates'}}</dialog-header>
            <q-card-section>
                <q-tabs v-model="tab" align="justify"
                    spread
                    class="sx-tabs"
                    active-bg-color='primary' 
                    indicator-color="transparent" 
                    content-class="bg-sx-light-gray" v-if="!onlyRecord && !onlyMetadata">
                    <q-tab name="record" label="Content"></q-tab>
                    <q-tab name="metadata" label="Metadata"></q-tab>
                </q-tabs>
                <q-tab-panels v-model="tab" style="border-top: dashed #d2d2d2 1px" class="q-mt-sm">
                    <q-tab-panel name="record">
                        <record-templates v-bind="$attrs"></record-templates>
                    </q-tab-panel>
                    <q-tab-panel name="metadata" class="q-pa-none">
                        <metadata-templates show-button v-bind="$attrs"></metadata-templates>
                    </q-tab-panel>
                </q-tab-panels>
                <slot name="after"></slot>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style>
    
</style>

<script>
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import RecordTemplates from "./RecordTemplates.vue";
    import {ref, toRefs} from "vue";

    // import MetadataDescription from "./MetadataDescription";
    import MetadataTemplates from "@screenx/sxmetadata/components/MetadataTemplates.vue"

    export default {
        components: {RecordTemplates, DialogHeader, MetadataTemplates},
        props: {
            onlyRecord: {
                type: Boolean,
                default: false,
            },
            onlyMetadata: {
                type: Boolean,
                default: false,
            },
        },
        setup(props){
            const template = ref(true);
            const edit = ref(true);
            const md = ref(null);

            const {onlyMetadata} = toRefs(props);

            function save(){
                console.log(md.value.save());
                // window.localStorage.setItem("metadata", JSON.stringify(md.value.save()));
            }

            function load(){
                const d = window.localStorage.getItem("metadata")
                if(d){
                    md.value.load(JSON.parse(d));
                }
                // window.localStorage.setItem("metadata", md.value.metadata);
            }

            function validate(){
                md.value.validate();
            }

            const tab = ref("record");
            if(onlyMetadata.value){
                tab.value = "metadata";
            }


            return {template, edit, md, save, load, validate, tab}
        }
    }
    
</script>
<template>
    <q-card class="rec-meta" style="border-top: 0px; border-radius: 3px !important;">
        <div class="flex justify-between items-center q-pl-md q-pa-xs fs-09 fw-500 bg-primary text-white">
            <div class="flex items-end grid-gap-05 lh-1 q-py-sm">
                <q-icon name="fas fa-list" color="white" class=""></q-icon>
                <span>Metadata</span>
            </div>
            <div v-if="!noEdit">
                <q-btn class="edit-btn fs-08" icon="far fa-edit" flat dense color="warning" @click="openDialog(true)">
                    <q-tooltip>Edit metadata</q-tooltip>
                </q-btn>
            </div>
        </div>

        <div v-if="modelValue && Object.keys(modelValue).length > 0" class="full-width" style="overflow-x: auto; max-width: 100%">
            <metadata-block v-for="(metadata, idx) in modelValue" :metadata="metadata" :show-title="false" :key="idx" />
        </div>
        <div class="q-px-md q-py-sm text-grey-7 text-italic" v-else>No metadata</div>
    </q-card>

    <input v-if="!noEdit" type="hidden" :value="metaValue" name="metadata">
    <q-dialog v-if="templates.size > 0" v-model="dialog" @update:model-value="openDialog" full-width full-height >
        <q-card>
            <dialog-header class="dialog-header-dark">
                Review selected template
            </dialog-header>

            <q-card-section>
                <metadata-edit-block v-for="me in metadataEdit" v-model="me.data" :name="me.name" />
                <!-- <metadata-edit-block v-for="(d, idx) in metadataSource" :metadata="d.metadata" :template="d.template" :key="idx" :ref="(el) => (metadataRefs[idx] = el)" /> -->
            </q-card-section>

            <q-card-actions align="right" class="q-ma-none" style="border-top: solid #d2d2d2 1px">
                <q-btn label="Other templates" color="primary" dense padding="sm" class="fs-08" size="sm" icon="far fa-chevron-left" @click="metaDialog=true"></q-btn>
                <q-btn dense class="fs-08" padding="sm" label="Save" color="sx-dark-green" icon="far fa-save" @click="submit" />
                <q-btn dense class="fs-08" padding="sm" label="Delete" color="negative" icon="far fa-trash-alt" @click="del" />
            </q-card-actions>
        </q-card>
    </q-dialog>

    <record-templates-dialog @use-template="loadTemplate" only-metadata v-model="metaDialog" use-button object-type="sxnotebook.recordversion" />
</template>

<style>
    .rec-meta .q-chip{
        font-size: inherit !important;
    }
</style>

<style scoped>
    .sx-row .sx-label{
        color: var(--sx-black) !important;
        font-size: 0.6rem;
    }

    .rec-meta .sx-row{
        grid-template-columns: 180px auto;
    }
</style>

<script>
    import {ref, toRefs, computed, nextTick, watch} from "vue";
    import {Dialog, Notify} from "quasar";
    import axios from "axios";

    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordTemplatesDialog from "./RecordTemplatesDialog";

    // import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
    import MetadataBlock from "@screenx/sxmetadata/components/MetadataBlock";
    import MetadataEditBlock from "@screenx/sxmetadata/components/MetadataEditBlock";
    import {templateMetadataCombine} from "@screenx/sxmetadata/components/utils";
    import {urls} from "@screenx/core/utils";

    import OntologyChip from "./OntologyChip";

    export default {
        props: {
            modelValue: Object,
            noHeader: {
                type: Boolean,
                default: false,
            },
            noEdit: {
                type: Boolean,
                default: false,
            },
            // metadataTemplates: Object,
        },
        emits: ["update:modelValue"],
        components: {/*MetadataDescription,*/ MetadataBlock, MetadataEditBlock, DialogHeader, RecordTemplatesDialog, OntologyChip},
        setup(props, {emit}){
            const {modelValue} = toRefs(props);
            const dialog = ref(false);
            const metaDialog = ref(false);

            // const localValue = ref({}); // keep values locally until save, only them propagate them up
            // watch(modelValue, function(){
            //     const val = {};
            //     for(const id of Object.keys(modelValue.value)){
            //         val[id] = modelValue.value[id].data;
            //     }
            //     localValue.value = val;
            // }, {immediate: true});

            const metadataEdit = ref(null);
            function openDialog(val){
                const medit = [];
                if(val && (!modelValue.value ||  Object.keys(modelValue.value).length == 0)){
                    for(const tid of Object.keys(modelValue.value)){
                        const mval = modelValue.value[tid];
                        const template = templates.value.get(Number(tid));
                        const rv = {name: template.name, data: templateMetadataCombine(template, mval)};
                        medit.push(rv);
                    }
                    // return;
                }
                console.log(medit);
                if(medit.length){
                    metadataEdit.value = medit;
                    metaDialog.value = false;
                    dialog.value = true;
                }
                else{
                    metaDialog.value = true;
                }


                // dialog.value = false;
            }

            // const edit = ref(false);
            // const template = ref(null);

            async function loadTemplate(data){
                // const v = {};
                // v[data.pk] = [];
                // localValue.value = v;
                metadataEdit.value = [{name: data.name, data: templateMetadataCombine(data)}];
                console.log(metadataEdit.value);
                dialog.value = true;
                metaDialog.value = false;
                templates.value.set(data.pk, data);
                // await nextTick();
                // template.value = data;
                // edit.value = false;
            }

            // const metadataRefs = ref({});

            function createMetadataObject(source) {
                return {
                    [source.id]: {
                        data: source.data,
                        detail_url: source.detail_url,
                        modified: source.modified,
                        mandatory: source.mandatory,
                        public: source.public,
                        name: source._label ?? source.name,
                        objecttype: source.objecttype,
                    }
                };
            }

            async function submit() {
                // const refs = Object.values(metadataRefs.value || {});

                // for (const metadataRef of refs) {
                //     if (!metadataRef) continue;

                //     if (!metadataRef.validate()) {
                //         Notify.create({
                //             message: "Please fix errors in metadata",
                //             type: "negative",
                //         });
                //         return;
                //     }
                //     const m = metadataRef.save();
                //     emit("update:modelValue", createMetadataObject(m));
                // }
                dialog.value = false;
            }

            function del(){
                Dialog.create({
                    title: "Metadata remove confirmation",
                    message: "Are you sure you want to remove metadata from this record?",
                    cancel: true,
                }).onOk(function(){
                    emit("update:modelValue", {});
                    dialog.value = false;
                });
            }

            const metaValue = computed(function(){
                return JSON.stringify(modelValue.value);
            });

            const templates = ref(new Map());

            async function getTemplates(){
                const ids = []
                for(const id of Object.keys(modelValue.value)){
                    if(!templates.value.has(id)){
                        ids.push(id);
                    }
                }
                if(ids.length){
                    const resp = (await axios.get(await urls("api:MetadataTemplate-list"), {params: {ids}})).data;
                    for(const res of resp.results){
                        templates.value.set(res["id"], res);
                    }
                }
            }

            getTemplates();


            // const metadataSource = computed(() => {
            //     const md = {};
            //     if (template.value){
            //         md[template.value.id] = {template: template.value, metadata: createMetadataObject(template.value)[template.value.id]};
            //     }
            //     else if (modelValue.value && Object.keys(modelValue.value).length > 0) {
            //         // assuming there is always only one metadata object for record
            //         const [key, obj] = Object.entries(modelValue.value)[0];
            //         for (const [tid, t] of templates.value.entries()) {
            //             if (tid === Number(key)) {
            //                 md[t.id] = {template: t, metadata: obj};
            //                 break;
            //             }
            //         }
            //     }
            //     return md;
            // });

            return {
                dialog, metaDialog, openDialog, loadTemplate, /*edit,*/ submit, del, // , localValue,
                metaValue, metadataEdit, /* template, metadataSource,*/ templates, /*metadataRefs,*/
            }
        }
    }
</script>
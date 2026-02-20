<template>
    <q-card class="rec-meta" style="border-top: 0px; border-radius: 3px !important;">
        <div class="flex justify-between items-center q-pl-md q-pa-xs fs-09 fw-500 bg-primary text-white">
            <div class="flex items-end grid-gap-05 lh-1 q-py-sm">
                <q-icon name="fas fa-list" color="white" class=""></q-icon>
                <span>Metadata</span>
            </div>
            <div v-if="!noEdit">
                <q-btn class="edit-btn fs-08" icon="far fa-edit" flat dense color="warning" @click="dialog=true;">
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
    <q-dialog v-model="dialog" full-width full-height >
        <q-card>
            <dialog-header class="dialog-header-dark">
                Edit metadata
            </dialog-header>

            <q-card-section>
                <metadata-edit-block
                    v-for="me in metadataEdit"
                    v-model="me.data"
                    :name="me.name"
                    :mandatory="me.mandatory"
                    :ref="(el) => (metadataRefs[me.templateId] = el)"
                    @update:removeBlock="removeBlock(me.templateId)"
                />
            </q-card-section>

            <q-card-actions align="right" class="q-ma-none" style="border-top: solid #d2d2d2 1px">
                <q-btn
                    label="Add general metadata" color="primary" dense padding="sm" class="fs-08" size="sm"
                    icon="far fa-plus-circle" @click="addGeneral" v-if="!metadataEdit[0]"
                />
                <q-btn label="Use template" color="primary" dense padding="sm" class="fs-08" size="sm" icon="far fa-chevron-left" @click="metaDialog=true" />
                <q-btn dense class="fs-08" padding="sm" label="Save" color="sx-dark-green" icon="far fa-save" @click="submit" />
                <q-btn dense class="fs-08" padding="sm" label="Delete" color="negative" icon="far fa-trash-alt" @click="clear" />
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
    import {Dialog, Notify, extend} from "quasar";
    import axios from "axios";

    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import RecordTemplatesDialog from "./RecordTemplatesDialog.vue";

    import MetadataBlock from "@screenx/sxmetadata/components/MetadataBlock.vue";
    import MetadataEditBlock from "@screenx/sxmetadata/components/MetadataEditBlock.vue";
    import {templateMetadataCombine, exportMetadata} from "@screenx/sxmetadata/components/utils.js";
    import {urls} from "@screenx/core/utils.js";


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
        },
        emits: ["update:modelValue"],
        components: {MetadataBlock, MetadataEditBlock, DialogHeader, RecordTemplatesDialog},
        setup(props, {emit}){
            const {modelValue} = toRefs(props);
            const dialog = ref(false);
            const metaDialog = ref(false);
            const metadataEdit = ref({});

            const templates = ref(new Map());

            const generalTemplate = {
                "id": 0,
                "pk": 0,
                "_label": "General metadata",
                "name": "General metadata",
                "public": false,
                "mandatory": true,
                "data": [],
            };
            templates.value.set(0, generalTemplate);
            
            function addGeneral(){
                loadTemplate(templates.value.get(0));
            };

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

                if(Object.keys(modelValue.value || {}).length > 0) {
                    for (const tid of Object.keys(modelValue.value)) {
                        const mval = modelValue.value[tid];
                        if (templates.value.has(Number(tid))) {
                            const template = templates.value.get(Number(tid));
                            metadataEdit.value[tid] = {
                                name: template.name,
                                mandatory: template.mandatory,
                                data: [template, mval],
                                templateId: tid
                            };
                        } else {
                            metadataEdit.value[0].data[1] = [...metadataEdit.value[0].data[1], ...mval];
                        }
                    }
                } else {
                    const rv = {name: generalTemplate.name, data: [generalTemplate, []], templateId: 0};
                    metadataEdit.value[0] = rv;
                }
                for (const me of Object.values(metadataEdit.value)) {
                    me.data = templateMetadataCombine(...me.data)
                }
            }

            getTemplates();

            async function loadTemplate(data){
                const newTemplate = {name: data.name, data: templateMetadataCombine(data), templateId: data.id};

                // Check if template already exists to avoid duplicates
                if (!(data.id in Object.keys(metadataEdit.value))) {
                    metadataEdit.value[data.id] = newTemplate;
                }

                dialog.value = true;
                metaDialog.value = false;
                templates.value.set(data.pk, data);
            }

            const metadataRefs = ref({});

            async function submit() {
                let allOk = true;
                const res = {};
                for(const {templateId, data} of Object.values(metadataEdit.value)){
                    const mref = metadataRefs.value[templateId];
                    if(!mref.validate()){
                        allOk = false;
                    }
                    else{
                        const em = exportMetadata(data);
                        if(em.length){
                            res[templateId] = em;
                        }
                    }
                }
                if(allOk){
                    emit("update:modelValue", res);
                    dialog.value = false;
                }

            }

            function removeBlock(id) {
                delete metadataEdit.value[id];
            }

            function clear(){
                Dialog.create({
                    title: "Metadata remove confirmation",
                    message: "Are you sure you want to remove metadata from this record?",
                    cancel: true,
                }).onOk(function(){
                    const id2remove = [];
                    for (const id of Object.keys(metadataEdit.value)) {
                        const e = metadataEdit.value[id];
                        if (!e.mandatory) {
                            id2remove.push(id);
                        } else {
                            e.data = e.data.filter(d => d._meta.inTemplate);
                        }
                    }
                    for (const id of id2remove) {
                        removeBlock(id);
                    }
                    submit();
                    console.log(modelValue.value);
                });
            }

            const metaValue = computed(function(){
                return JSON.stringify(modelValue.value);
            });


            console.log(modelValue.value);
            return {
                dialog, metaDialog, loadTemplate, submit, clear,
                metaValue, metadataEdit, templates, metadataRefs,
                removeBlock, addGeneral
            }
        }
    }
</script>
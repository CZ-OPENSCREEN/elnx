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
                <metadata-edit-block v-for="me in metadataEdit" v-model="me.data" :name="me.name" :ref="(el) => (metadataRefs[me.templateId] = el)" />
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

            const metadataEdit = ref(null);
            function openDialog(val){
                const medit = [];
                if(val && Object.keys(modelValue.value || {}).length > 0){
                    for(const tid of Object.keys(modelValue.value)){
                        const mval = modelValue.value[tid];
                        const template = templates.value.get(Number(tid));
                        const rv = {name: template.name, data: templateMetadataCombine(template, mval), templateId: tid};
                        medit.push(rv);
                    }
                }
                if(medit.length){
                    metadataEdit.value = medit;
                    metaDialog.value = false;
                    dialog.value = true;
                }
                else{
                    metaDialog.value = true;
                }

            }

            async function loadTemplate(data){
                metadataEdit.value = [
                    {name: data.name, data: templateMetadataCombine(data), templateId: data.id}
                ];
                dialog.value = true;
                metaDialog.value = false;
                templates.value.set(data.pk, data);
            }

            const metadataRefs = ref({});

            async function submit() {
                let allOk = true;
                const res = {};
                for(const {templateId, data} of metadataEdit.value){
                    const mref = metadataRefs.value[templateId];
                    if(!mref.validate()){
                        allOk = false;
                    }
                    else{
                        res[templateId] = exportMetadata(data)
                    }
                }
                if(allOk){
                    emit("update:modelValue", res);
                    dialog.value = false;
                }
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

            return {
                dialog, metaDialog, openDialog, loadTemplate, submit, del, 
                metaValue, metadataEdit, templates, metadataRefs,
            }
        }
    }
</script>
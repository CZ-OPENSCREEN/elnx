<template>
    <q-card class="rec-meta" style="border-top: 0px; border-radius: 3px !important;">
        <div class="flex justify-between items-center q-pl-md q-pa-xs fs-09 fw-500 bg-primary text-white">
            <div class="flex items-end grid-gap-05 lh-1 q-py-sm">
                <q-icon name="sym_o_list" color="white" class=""></q-icon>
                <span>Metadata</span>
            </div>
            <div v-if="!noEdit">
                <q-btn class="edit-btn fs-08" icon="sym_o_edit_square" flat dense color="warning" aria-label="Edit metadata" @click="dialog=true;">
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
                    v-for="me in metadataEditArray"
                    :model-value="me.data"
                    @update:model-value="(data) => metadataEdit.set(me.templateId, deepFreeze({...me, data}))"
                    :name="me.name"
                    :mandatory="me.mandatory"
                    @update:removeBlock="removeBlock(me.templateId)"
                    ref="metadataRefs"
                />
                    <!-- :ref="(el) => (metadataRefs[me.templateId] = el)" -->
            </q-card-section>

            <q-card-actions align="right" class="q-ma-none" style="border-top: solid #d2d2d2 1px">
                <q-btn
                    label="Add general metadata" color="primary" dense padding="sm" class="fs-08" size="sm"
                    icon="sym_o_add_circle" @click="addGeneral" v-if="!metadataEdit.has(0)"
                />
                <q-btn label="Use template" color="primary" dense padding="sm" class="fs-08" size="sm" icon="sym_o_chevron_left" @click="metaDialog=true" />
                <q-btn dense class="fs-08" padding="sm" label="Save" color="sx-dark-green" icon="sym_o_save" @click="submit" />
                <q-btn dense class="fs-08" padding="sm" label="Delete" color="negative" icon="sym_o_delete" @click="clear" />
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
    import {ref, toRefs, computed, nextTick, watch, useTemplateRef} from "vue";
    import {Dialog, Notify, extend} from "quasar";
    import axios from "axios";

    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import RecordTemplatesDialog from "./RecordTemplatesDialog.vue";

    import MetadataBlock from "@screenx/sxmetadata/components/MetadataBlock.vue";
    import MetadataEditBlock from "@screenx/sxmetadata/components/MetadataEditBlock.vue";
    import {templateMetadataCombine, exportMetadata} from "@screenx/sxmetadata/components/utils.js";
    import {urls, keySort, deepFreeze} from "@screenx/core/utils.js";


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
            const metadataEdit = ref(new Map());
            const metadataEditArray = computed(function(){
                const res = [];
                const ids = [...metadataEdit.value.keys()];
                ids.sort(keySort(x=>x));
                for(const id of ids){
                    res.push(metadataEdit.value.get(id));
                }
                return res;
                // return [...metadataEdit.value.values()];
            });

            const templates = ref(new Map());

            const generalTemplate = deepFreeze({
                "id": 0,
                "pk": 0,
                "_label": "General metadata",
                "name": "General metadata",
                "public": false,
                "mandatory": true,
                "data": [],
            });
            templates.value.set(0, generalTemplate);

            function addGeneral(openDialog=true){
                loadTemplate(templates.value.get(0), openDialog);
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
                        templates.value.set(res["id"], deepFreeze(res));
                    }
                }

                if(Object.keys(modelValue.value || {}).length > 0) {
                    for (const [tidStr, mval] of Object.entries(modelValue.value)) {
                        const tid = Number(tidStr)
                        if (templates.value.has(tid)) {
                            const template = templates.value.get(tid);
                            metadataEdit.value.set(
                                tid,
                                deepFreeze({
                                    name: template.name,
                                    mandatory: template.mandatory,
                                    data: [template, mval],
                                    templateId: tid
                                })
                            );
                            // [tid] =
                        }
                        else{
                            if(!metadataEdit.value.has(0)){
                                addGeneral(false);
                            }
                            const general = metadataEdit.value.get(0)
                            metadataEdit.value.set(0, deepFreeze({
                                ...general,
                                data: [...general.data, ...mval]
                            }))
                            // metadataEdit.value[0].data[1] = [...metadataEdit.value[0].data[1], ...mval];
                        }
                    }
                } else {
                    addGeneral(false);
                    const rv = {name: generalTemplate.name, data: [generalTemplate, []], templateId: 0};
                    metadataEdit.value.set(0, deepFreeze(rv));
                }
                for(const [id, me] of metadataEdit.value.entries()){
                    const mdr = [];
                    for(const d of me.data){
                        mdr.push(d);
                    }
                    // TODO: whaaat?? function is not variadic
                    metadataEdit.value.set(id, deepFreeze({
                        ...me,
                        data: templateMetadataCombine(...mdr)
                    }))
                }
            }

            getTemplates();

            async function loadTemplate(data, opendDialog=true){
                console.assert(typeof data.id == "number")
                const newTemplate = {name: data.name, data: templateMetadataCombine(data), templateId: data.id};

                // Check if template already exists to avoid duplicates
                if(!metadataEdit.value.has(data.id)){
                    metadataEdit.value.set(data.id, deepFreeze(newTemplate));
                }

                if(opendDialog){
                    dialog.value = true;
                    metaDialog.value = false;
                }
                templates.value.set(data.pk, deepFreeze(data));
            }

            const metadataRefs = useTemplateRef("metadataRefs");

            function submit() {
                let allOk = true;
                const res = {};
                for(let idx = 0; idx<metadataEditArray.value.length; idx++){
                    const md = metadataEditArray.value[idx];
                    const data = md.data;
                    const mref = metadataRefs.value[idx];
                // for(const {templateId, data} of metadataEdit.value.values()){
                    // const mref = metadataRefs.value[templateId];
                    if(!mref.validate()){
                        allOk = false;
                    }
                    else{
                        const em = exportMetadata(data);
                        if(em.length){
                            res[md.templateId] = em;
                        }
                    }
                }
                if(allOk){
                    emit("update:modelValue", deepFreeze(res));
                    dialog.value = false;
                }

            }

            function removeBlock(id) {
                metadataEdit.value.delete(id);
            }

            function clear(){
                Dialog.create({
                    title: "Metadata remove confirmation",
                    message: "Are you sure you want to remove metadata from this record?",
                    cancel: true,
                }).onOk(function(){
                    const id2remove = [];
                    for(const [id, e] of metadataEdit.value.entries()){
                        // const e = metadataEdit.value[id];
                        if (!e.mandatory) {
                            id2remove.push(id);
                        } else {
                            metadataEdit.value.set(id, deepFreeze({
                                ...e,
                                data: e.data.filter(d => d._meta.inTemplate)
                            }))
                        }
                    }
                    for (const id of id2remove) {
                        removeBlock(id);
                    }
                    submit();
                });
            }

            const metaValue = computed(function(){
                return JSON.stringify(modelValue.value);
            });

            // function refFc(me){
            //     console.log("nig");
            //     return function(el){
            //         metadataRefs.value[me.templateId] = el;
            //         console.log(metadataRefs.value);
            //     }
            // }


            return {
                dialog, metaDialog, loadTemplate, submit, clear,
                metaValue, metadataEdit, templates,
                removeBlock, addGeneral, metadataEditArray, //, refFc
                deepFreeze
            }
        }
    }
</script>

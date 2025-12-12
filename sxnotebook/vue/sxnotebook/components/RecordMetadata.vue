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

        <div v-if="modelValue && modelValue.length > 0" class="full-width" style="overflow-x: auto; max-width: 100%">
            <div class="sx-table bg-white q-pb-sm">
                <div v-for="m in modelValue" class="sx-row">
                    <div class="sx-label" v-if="m.name.ontology">
                        <ontology-chip dense :data="m.name.value[0]"></ontology-chip>
                    </div>
                    <div class="sx-label" v-else>{{m.name.value}}</div>
                    <div class="sx-value" v-if="m.type == 'Ontology'">
                        <ontology-chip dense v-for="d in m.value.value" :data="d"></ontology-chip>
                    </div>
                    <div class="sx-value" v-else>{{m.value.value}}</div>
                </div>
            </div>
        </div>
        <div class="q-px-md q-py-sm text-grey-7 text-italic" v-else>No metadata</div>
    </q-card>

    <input v-if="!noEdit" type="hidden" :value="metaValue" name="metadata">
    <q-dialog :model-value="dialog" @update:model-value="openDialog" full-width full-height>
        <q-card>
            <dialog-header class="dialog-header-dark">
                Review selected template
            </dialog-header>

            <q-card-section class="sx-form q-pb-xs">
                <div class="q-px-md q-pt-md bg-grey-3">
                    <div class="metadata-subtitle">Template Details</div>
                    <div class="d-grid grid-md-col-2 grid-gap-05">
                        <q-input dense class="grid-md-col-span-1" :error="Boolean(nameErr)" :error-message="nameErr" label="Name" v-model="name" readonly></q-input>
                        <div class="flex justify-end items-start">
                            <q-btn class="q-pa-none" color="primary">
                                <q-toggle name="public" label="Public" class="fs-08 q-pr-md" color="sx-green" v-model="pub" readonly></q-toggle>
                            </q-btn>
                        </div>
                    </div>
                </div>
                <div class="q-px-md q-pt-md">
                    <div class="metadata-subtitle">Metadata Fields</div>
                    <metadata-description style="border-top: solid #d2d2d2 1px;" :init-data="modelValue || null" ref="mdRef" :edit="edit"></metadata-description>
                </div>
            </q-card-section>

            <q-card-actions align="right" class="q-ma-none" style="border-top: solid #d2d2d2 1px">
                <q-btn label="Select other template" color="primary" dense padding="sm" class="fs-08" size="sm" icon="far fa-file-check" @click="metaDialog=true"></q-btn>
                <q-btn dense class="fs-08" padding="sm" label="Save" color="sx-dark-green" icon="far fa-save" @click="submit" />
                <q-btn dense class="fs-08" padding="sm" label="Delete" color="negative" icon="far fa-trash-alt" @click="del" />
            </q-card-actions>
        </q-card>
    </q-dialog>

    <record-templates-dialog @use-template="loadTemplate" only-metadata v-model="metaDialog" use-button>
        <template #after>
            <div class="q-mt-sm q-pt-sm q-mx-sm" style="border-top: dashed #d2d2d2 1px">
                <q-btn label="Start from scratch" color="sx-dark-green fs-08" padding="sm" dense icon="far fa-file" @click="start"></q-btn>
            </div>
        </template>
    </record-templates-dialog>
</template>

<style>
    .rec-meta .q-chip{
        font-size: inherit !important;
    }
</style>

<style scoped>

    /*.rec-meta:hover .edit-btn{
        opacity: 1;
    }*/

    /*.edit-btn{
        float: right;
        opacity: 0;
        transition: opacity 0.3s;
    }*/

    /*.rec-meta .table{
        font-size: 0.8rem;
    }*/

    .sx-row .sx-label{
        color: var(--sx-black) !important;
        font-size: 0.6rem;
    }

    .rec-meta .sx-row{
        grid-template-columns: 180px auto;
    }
</style>

<script>
    import {ref, toRefs, computed, nextTick} from "vue";
    import {Dialog} from "quasar";

    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordTemplatesDialog from "./RecordTemplatesDialog";

    import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
    import OntologyChip from "./OntologyChip";

    export default {
        props: {
            modelValue: Array,
            noHeader: {
                type: Boolean,
                default: false,
            },
            noEdit: {
                type: Boolean,
                default: false,
            }
        },
        components: {MetadataDescription, DialogHeader, RecordTemplatesDialog, OntologyChip},
        setup(props, {emit}){
            const {modelValue} = toRefs(props);
            const dialog = ref(false);
            const metaDialog = ref(false);

            function openDialog(val){
                if(val && (!modelValue.value || modelValue.value.length == 0)){
                    metaDialog.value = true;
                    dialog.value = false;
                    return;
                }
                dialog.value = val;
            }

            const mdRef = ref(null);
            const edit = ref(false);

            async function loadTemplate(data){
                dialog.value = true;
                metaDialog.value = false;
                await nextTick();
                mdRef.value.load(data);
                edit.value = false;
            }

            function submit(){
                if(mdRef.value.validate()){
                    emit("update:modelValue", mdRef.value.save());
                    dialog.value = false;
                }
            }

            function del(){
                Dialog.create({
                    title: "Metadata remove confirmation",
                    message: "Are you sure you want to remove metadata from this record?",
                    cancel: true,
                }).onOk(function(){
                    emit("update:modelValue", null);
                    dialog.value = false;
                });
            }

            const metaValue = computed(function(){
                return JSON.stringify(modelValue.value);
            })

            return {
                dialog, metaDialog, openDialog, loadTemplate, mdRef, edit, submit, del,
                metaValue
            }
        }
    }
</script>
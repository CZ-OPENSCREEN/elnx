<template>
    <div class="rec-meta flex justify-between items-start">
        <h3 v-if="!modelValue || modelValue.length == 0">No metadata</h3>
        <div v-else>
            <h3 v-if="!noHeader">Metadata</h3>
            <div class="sx-table table">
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
        <div v-if="!noEdit">
            <q-btn class="edit-btn" icon="fa fa-edit" dense padding=".5em" rounded color="primary" @click="openDialog(true)">
                <q-tooltip>Edit metadata</q-tooltip>
            </q-btn>
        </div>
    </div>

    <input v-if="!noEdit" type="hidden" :value="metaValue" name="metadata">
    <q-dialog :model-value="dialog" @update:model-value="openDialog" full-width full-height>
        <q-card>
            <dialog-header>
                Modify recod metadata
                <template #right>
                    <div class="q-mr-md q-gutter-md">
                        <q-toggle v-model="edit" label="Edit"></q-toggle>
                        <q-btn flat label="Select template" color="primary" @click="metaDialog=true"></q-btn>
                    </div>
                </template>
            </dialog-header>
            <q-card-section>
                <metadata-description ref="mdRef" :edit="edit" :init-data="modelValue || null" />
            </q-card-section>
            <q-card-actions>
                <q-btn label="Save" color="positive" @click="submit" />
                <q-btn label="Delete" color="negative" @click="del" />
            </q-card-actions>
        </q-card>
    </q-dialog>

    <record-templates-dialog @use-template="loadTemplate" only-metadata v-model="metaDialog" use-button>
        <template #after>
            <h3>OR</h3>
            <q-btn label="Start from scratch" color="accent" @click="start"></q-btn>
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

    .rec-meta .table{
        font-size: .7em;
    }

    .rec-meta .sx-row{
        grid-template-columns: 150px auto;
    }
</style>

<script>
    import {ref, toRefs, computed} from "vue";
    import {Dialog} from "quasar";

    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordTemplatesDialog from "./RecordTemplatesDialog";

    import MetadataDescription from "./MetadataDescription";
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
                dialog.value = val;
                if(val && (!modelValue.value || modelValue.value.length == 0)){
                    metaDialog.value = true;
                }
            }

            const mdRef = ref(null);
            const edit = ref(false);

            function loadTemplate(data){
                mdRef.value.load(data);
                metaDialog.value = false;
                edit.value = false;                
            }

            function start(){
                edit.value = true;
                metaDialog.value = false;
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
                dialog, metaDialog, openDialog, loadTemplate, mdRef, start, edit, submit, del,
                metaValue
            }
        }
    }
</script>
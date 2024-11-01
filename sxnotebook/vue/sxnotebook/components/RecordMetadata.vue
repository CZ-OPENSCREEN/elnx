<template>
    <div class="rec-meta">
        <q-btn class="edit-btn" icon="fa fa-edit" rounded color="primary" @click="openDialog(true)"></q-btn>
        <h3 v-if="!modelValue || modelValue.length == 0">No metadata</h3>
        <div v-else>
            <h3>Metadata</h3>
            <div v-for="m in modelValue">
                <span>{{m.name.value.label || m.name.value}}</span>
                <span>{{m.value?.value?.label || m.value?.value}}</span>
            </div>
        </div>
    </div>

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

<style scoped>

    .rec-meta:hover .edit-btn{
        opacity: 1;
    }

    .edit-btn{
        float: right;
        opacity: 0;
        transition: opacity 0.3s;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {Dialog} from "quasar";

    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordTemplatesDialog from "./RecordTemplatesDialog";

    import MetadataDescription from "./MetadataDescription";

    export default {
        props: ["modelValue"],
        components: {MetadataDescription, DialogHeader, RecordTemplatesDialog},
        setup(props, {emit}){
            const {modelValue} = toRefs(props);
            const dialog = ref(false);
            const metaDialog = ref(false);

            function openDialog(val){
                dialog.value = val;
                if(val && !modelValue.value){
                    metaDialog.value = true;
                }
            }

            const mdRef = ref(null);

            function loadTemplate(data){
                mdRef.value.load(data);
                metaDialog.value = false;

            }

            const edit = ref(false);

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

            return {
                dialog, metaDialog, openDialog, loadTemplate, mdRef, start, edit, submit, del
            }
        }
    }
</script>
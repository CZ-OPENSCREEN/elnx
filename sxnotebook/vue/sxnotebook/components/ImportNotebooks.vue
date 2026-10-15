<template>
    <q-dialog v-model="dialogVisible">
        <q-card class="import-dialog">
            <dialog-header>
                <span v-if="project">
                    Import records to project {{project.name}}
                    <template v-if="collection">, {{collection.name}}</template>
                </span>
                <span v-else>
                    Import lab notebooks
                </span>
            </dialog-header>
            <q-card-section>
                <q-form ref="form" @submit.prevent="submit" id="recordImportForm">
                    <q-file v-model="importFile" name="file" label="Import ELNX .zip or .eln files" accept=".zip, .eln">
                        <template #prepend>
                            <q-icon name="sym_o_attach_file"></q-icon>
                        </template>
                    </q-file>
                </q-form>
            </q-card-section>
            <q-card-actions align="right">
                    <q-btn type="submit" label="Import" color="accent" form="recordImportForm"></q-btn>
            </q-card-actions>
        </q-card>
    </q-dialog>
</template>

<style>
    .import-dialog{
        max-width: calc(100vw - 72px);
        width: 600px;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs, computed} from "vue";
    import {Cookies} from "quasar";
    import {asyncTasks} from "@screenx/core/utilsAsync.js";
    import {urls} from "@screenx/core/utils.js";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";

    export default {
        props: ["project", "collection", "modelValue"],
        emits: ["submitted"],
        components: {DialogHeader},
        setup(props, {emit}){
            const {project, collection} = toRefs(props);
            const form = ref(null);
            
            const importFile = ref(null);
            // const importCollection = ref(null);
            const {add: addTask} = asyncTasks();

            const dialogVisible = computed({
                get: () => props.modelValue,
                set: (val) => emit("update:modelValue", val)
            });

            async function submit(evt){
                if(importFile.value){
                    const fd = new FormData(form.value.$el);
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    if(project.value){
                        fd.set("project", project.value.id);
                        if(collection.value){
                            fd.set("collection", collection.value.id);
                        }
                    }
                    const resp = await axios.post(await urls("notebook:import-records"), fd);
                    addTask(resp.data.taskId, `Import: ${importFile.value.name}`, true);
                    importFile.value = null;
                    emit("submitted");
                    emit("update:modelValue", false);
                }
            }

            return {
                form, importFile, dialogVisible, submit
            }
        }
    }
</script>
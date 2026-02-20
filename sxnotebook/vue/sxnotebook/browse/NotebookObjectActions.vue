<template>
    <project-actions
        v-bind="$attrs" :object="object" :cfg="cfg" :extra-actions="extraActions"
        :menu="type == 'table'" :type="type"
    />
    <q-dialog v-model="showArchiveDialog">
        <q-card style="min-width: 300px">
            <q-card-section>
                <div class="text-h6">Choose Archive Format</div>
            </q-card-section>
            <q-card-section class="q-pt-none">
                <div class="column gap-2">
                    <q-btn 
                        color="secondary" 
                        label="ZIP" 
                        @click="confirmArchive('zip')"
                        class="q-mb-sm"
                    />
                    <q-btn 
                        color="secondary" 
                        label="ELN" 
                        @click="confirmArchive('eln')"
                    />
                </div>
            </q-card-section>
            <q-card-actions align="right">
                <q-btn flat label="Cancel" color="primary" @click="showArchiveDialog = false" />
            </q-card-actions>
        </q-card>
    </q-dialog>

</template>

<script>
    import {ref, toRefs} from "vue";
    import axios from "axios";
    import {Cookies} from "quasar";

    import ProjectActions from "@screenx/core/browse/rows/ProjectActions.vue";
    import {asyncTasks} from "@screenx/core/utilsAsync.js";

    import {archiveNotebooks} from "../utils.js";

    export default {
        components: {ProjectActions},
        props: ["object", "cfg", "type"],
        setup(props){
            const {object, cfg} = toRefs(props);
            const extraActions = [];

            const {add} = asyncTasks();

            const showArchiveDialog = ref(false);

            const selectedProjectId = ref(null);

            function confirmArchive(format) {
                showArchiveDialog.value = false;
                archiveNotebooks([selectedProjectId.value], format);
            }

            extraActions.push({
                name: "subproject",
                label: "Archive notebook",
                icon: "far fa-download",
                cfg: {
                    // type: "a",
                    // href: `${cfg.value.urls.export}?ids=${object.value.pk}&format=zip`
                    async onClick(){
                        selectedProjectId.value = object.value.pk;
                        showArchiveDialog.value = true;
                        // const fd = new FormData();
                        // fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                        // fd.set("ids", object.value.pk);
                        // fd.set("format", "zip")
                        // const {async: taskId, name} = (await axios.post(cfg.value.urls.export, fd)).data;
                        // add(taskId, name);
                        // return;
                    }
                },
            })

            return {
                extraActions, showArchiveDialog, confirmArchive
            }
        }
    }

</script>

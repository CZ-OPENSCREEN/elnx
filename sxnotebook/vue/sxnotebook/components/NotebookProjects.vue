<template>
	<div class="bg-sx-light-gray" style="border-bottom: solid var(--sx-light-black) 2px;">
        <div class="sx-container q-py-sm">
            <div class="sx-top q-py-sm">
                <div v-if="projects" class="sx-title fw-500 fs-12">
                    <q-icon name="sym_o_book_2" class="q-mr-sm" />
                    <div>Lab notebook</div>
                </div>

                <div class="flex grid-gap-01 sx-title fw-500 fs-12" v-else>
                    <q-icon name="sym_o_book_2" class="q-mr-sm" />
                    <a :href="notebookUrl">Lab notebook</a>
                </div>

                <div v-if="projects" class="flex">
                    <q-btn color="accent" icon="sym_o_add" class="q-mr-sm" @click="eidtProject()" v-if="permissions.add">
                        <q-tooltip>Add new project</q-tooltip>
                    </q-btn>
                    <div class="fs-12 fw-500 text-sx-white bg-sx-black rounded-borders q-px-md flex items-center">
                        <q-tooltip>Number of projects</q-tooltip>
                        {{ projects.length }}
                    </div>
                </div>
            </div>
        </div>
    </div>

    <div>
        <q-card class="sx-container q-mt-lg">
            <q-list class="q-px-sm">
                <q-item v-for="p in projects" class="project-notebook">
                    <div class="q-py-xs flex items-center full-width justify-between grid-gap-05">
                        <div class="flex items-center">
                            <div>
                                <q-icon name="sym_o_description" class="q-mr-sm fs-12" />
                                <a :href="p.notebook_url" class="fs-11 fw-500">
                                    {{p.name}}
                                </a>
                                <q-btn icon="sym_o_edit_square" v-if="permissions.edit" flat dense size="sm" class="q-ml-md" @click="eidtProject(p.id)">
                                    <q-tooltip>Edit experiment</q-tooltip>
                                </q-btn>
                                <div class="flex items-center grid-gap-025 q-mt-xs">
                                    <q-chip color="sx-green" class="q-ma-none text-sx-white" size="sm">Created: {{ new Date(p.created).toDateString() }}</q-chip>
                                    <q-chip v-if="p.edited" color="sx-blue" class="q-mx-none text-sx-white" size="sm">
                                        <q-tooltip>Last edit</q-tooltip>
                                        <q-icon name="sym_o_edit_square" class="q-mr-xs" />
                                        {{ new Date(p.edited).toDateString() }}
                                    </q-chip>
                                    |
                                    <q-chip class="q-ma-none text-sx-white" size="sm" color="primary" v-for="r in p.roles">
                                        <q-icon v-if="r.role == 'supervisor'" name="sym_o_crown" class="q-mr-xs" />
                                        {{ r.user.fullname }}
                                    </q-chip>
                                </div>
                            </div>
                        </div>
                        <div class="d-grid grid-gap-025">
                            <q-chip color="primary" class="q-ma-none q-pr-sm text-sx-white" size="md">
                                <!-- <q-tooltip>Show project collections</q-tooltip> -->
                                <q-icon name="sym_o_content_copy" class="q-mr-sm" />
                                Collections
                                <q-badge color="sx-green" rounded class="fw-500 q-ml-md">{{ p.collections.length }}</q-badge>
                            </q-chip>

                            <div class="flex justify-end">
                                <q-chip color="primary" class="q-ma-none q-pr-sm text-sx-white" size="md">
                                    <q-icon name="sym_o_menu" class="q-mr-sm" />
                                    Records
                                    <q-badge color="sx-green" rounded class="fw-500 q-ml-md">{{ p.record_count }}</q-badge>
                                </q-chip>
                            </div>
                        </div>
                    </div>
                </q-item>
            </q-list>
        </q-card>
    </div>
    <q-dialog :model-value="projectFormAttrs!==null" @hide="projectFormAttrs=null" full-height full-width>
        <q-card>
            <q-card-section>
                <edit-project-form @cancel="projectFormAttrs=null" @success="onSuccess" v-bind="projectFormAttrs"></edit-project-form>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<script>
    import { ref, inject } from 'vue';
    import axios from "axios";

    import {urls} from "@screenx/core/utils.js";
    import EditProjectForm from "@screenx/core/edit_project/EditProjectForm.vue";

    export default {
        props: ["projects", "permissions"],
        components: {EditProjectForm},
        inheritAttrs: false,

        setup(){
            const notebookUrl = ref("");
            urls("notebook:notebook").then((nurl)=>{
                    notebookUrl.value = nurl;
            });
            const user = inject("user");

            const projectFormAttrs = ref(null);

            async function eidtProject(id=null){
                const params = [];
                if(id){
                    params.push(id);
                }
                const res = (await axios.get(
                    await urls(`projects:${id ? 'edit' : 'add'}`, params),
                    {
                        headers: {
                            "Accept": "application/json",
                        }
                    }
                )).data;

                if(id === null){
                    const d = res.rolesForm.data[0];
                    d.role = "supervisor";
                    d.user = {value: user.pk};
                }

                projectFormAttrs.value = res;
            }

            function onSuccess(){
                window.location.reload();
            }

            return {
                // icon,
                notebookUrl, projectFormAttrs, eidtProject, onSuccess
            }
        },
    }
</script>

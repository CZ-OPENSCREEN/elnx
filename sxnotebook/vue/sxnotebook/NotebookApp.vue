<template>
    <screenx-template>
        <template #page>
            <template  v-if="projects">
                <div class="bg-sx-light-gray" style="border-bottom: solid var(--sx-light-black) 2px;">
                    <div class="sx-container q-py-sm">
                        <div class="sx-top q-py-sm">
                            <div v-if="projects" class="sx-title fw-500 fs-12">
                                <i class="fas fa-book q-mr-sm"></i>
                                <div>Lab notebook</div>
                            </div>
                            
                            <div class="flex grid-gap-01 sx-title fw-500 fs-12" v-else>
                                <i class="fas fa-book q-mr-sm"></i>
                                <a :href="notebookUrl">Lab notebook</a>
                            </div>

                            <div v-if="projects" class="fs-12 fw-500 text-sx-white bg-sx-black rounded-borders q-px-md">
                                <q-tooltip>Number of projects</q-tooltip>
                                {{ projects.length }}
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
                                            <i class="far fa-file-alt q-mr-sm fs-12"></i>
                                            <a :href="p.notebook_url" class="fs-11 fw-500">
                                                {{p.name}}
                                            </a>
                                            <div class="flex items-center grid-gap-025 q-mt-xs">
                                                <q-chip color="sx-green" class="q-ma-none text-sx-white" size="sm">Created: {{ new Date(p.created).toDateString() }}</q-chip>
                                                <q-chip v-if="p.edited" color="sx-blue" class="q-mx-none text-sx-white" size="sm">
                                                    <q-tooltip>Last edit</q-tooltip>
                                                    <i class="fas fa-edit q-mr-xs"></i>
                                                    {{ new Date(p.edited).toDateString() }}
                                                </q-chip>
                                                |
                                                <q-chip class="q-ma-none text-sx-white" size="sm" color="primary" v-for="r in p.roles">
                                                    <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                                                    {{ r.user.fullname }}
                                                </q-chip>
                                            </div>
                                        </div>
                                    </div>
                                    <div class="d-grid grid-gap-025">
                                        <q-chip color="primary" class="q-ma-none q-pr-sm text-sx-white" size="md">
                                            <!-- <q-tooltip>Show project collections</q-tooltip> -->
                                            <i class="far fa-copy q-mr-sm"></i>
                                            Collections
                                            <q-badge color="sx-green" rounded class="fw-500 q-ml-md">{{ p.collections.length }}</q-badge>
                                        </q-chip>
                                        
                                        <div class="flex justify-end">
                                            <q-chip color="primary" class="q-ma-none q-pr-sm text-sx-white" size="md">
                                                <i class="far fa-bars q-mr-sm"></i>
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
            </template>

            <lab-notebook v-bind="$attrs" v-else></lab-notebook>
        </template>
    </screenx-template>
</template>

<style scoped>
    .project-notebook + .project-notebook{
        border-top: solid 1px #d2d2d2;
    }
</style>

<script>
    const icon = require("/src/assets/img/icons/project_icon.svg");
    import { ref } from 'vue';
    import ScreenxTemplate from "/src/ScreenxTemplate";
    import LabNotebook from "./components/LabNotebook";
    import {urls} from "@screenx/core/utils";

    export default {
        props: ["projects"],
        components: {LabNotebook, ScreenxTemplate},
        inheritAttrs: false,

        setup(){
            const notebookUrl = ref("");
            urls("notebook:notebook").then((nurl)=>{
                    notebookUrl.value = nurl;
            });
            return {
                icon, notebookUrl
            }
        },
    }
</script>

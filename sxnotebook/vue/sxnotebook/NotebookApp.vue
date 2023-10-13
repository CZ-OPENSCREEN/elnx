<template>
    <screenx-template>
        <template #page>
            <div class="sx-container q-my-lg">
                <div class="sx-top q-py-sm">
                    <div class="sx-title fw-500">
                        <i class="fas fa-book q-mr-sm"></i>
                        Lab notebook
                    </div>
                    <div v-if="projects" class="fs-12 fw-500 text-sx-white bg-sx-black rounded-borders q-px-md">
                        <q-tooltip>Number of projects</q-tooltip>
                        {{ projects.length }}
                    </div>
                </div>
                <template  v-if="projects">
                    <q-card>
                        <q-list class="q-px-sm">
                            <q-item v-for="p in [projects[0], projects[0]]" class="project-notebook">
                                <div class="q-py-xs flex items-center full-width justify-between">
                                    <div class="flex items-center">
                                        <div>
                                            <i class="far fa-file-alt q-mr-sm fs-12"></i>
                                            <a :href="p.notebook_url" class="fs-11 fw-500">
                                                {{p.name}}
                                            </a>
                                            <div class="flex items-center grid-gap-025 q-mt-xs">
                                                <q-chip color="sx-green" class="q-ma-none text-sx-white" size="sm">Created: {{ new Date(p.created).toDateString() }}</q-chip>
                                                |
                                                <q-chip class="q-ma-none text-sx-white" size="sm" color="primary" v-for="r in p.roles">
                                                    <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                                                    {{ r.user.fullname }}
                                                </q-chip>
                                            </div>
                                        </div>
                                    </div>
                                    <q-chip color="sx-blue" class="fs-08 q-mx-none text-sx-white" size="sm">
                                        <q-tooltip>Last edit</q-tooltip>
                                        <i class="fas fa-edit q-mr-xs"></i>
                                        {{ new Date(p.created).toDateString() }}
                                    </q-chip>
                                </div>
                            </q-item>
                        </q-list>
                    </q-card>
                </template>
                <lab-notebook v-bind="$attrs" v-else></lab-notebook>
            </div>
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
    import ScreenxTemplate from "/src/ScreenxTemplate";
    
    import LabNotebook from "./components/LabNotebook";

    export default {
        props: ["projects"],
        components: {LabNotebook, ScreenxTemplate},
        inheritAttrs: false,

        setup(){
            return {
                icon
            }
        }
    }
</script>

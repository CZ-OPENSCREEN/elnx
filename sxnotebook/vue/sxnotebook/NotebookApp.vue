<template>
    <screenx-template>
        <template #page>
            <notebook-projects v-if="projects" :projects="projects" :permissions="permissions"></notebook-projects>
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
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    import LabNotebook from "./components/LabNotebook.vue";
    import NotebookProjects from "./components/NotebookProjects.vue";
    export default {
        components: {
            // ScreenxTemplate,
            LabNotebook, NotebookProjects,
    },
        props: ["projects", "permissions"]
    }
</script>

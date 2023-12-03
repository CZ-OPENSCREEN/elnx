<template>
    <elnx-template>
        <template #page>
            <notebook-projects v-if="projects" :projects="projects" :permissions="permissions"></notebook-projects>
            <lab-notebook v-bind="$attrs" v-else></lab-notebook>
        </template>
    </elnx-template>
</template>

<script>
    import ElnxTemplate from "/src/ElnxTemplate";
    import LabNotebook from "@screenx/sxnotebook/components/LabNotebook";
    import NotebookProjects from "@screenx/sxnotebook/components/NotebookProjects";
    export default {
        components: {LabNotebook, NotebookProjects, ElnxTemplate},
        props: ["projects", "permissions"]
    }
</script>
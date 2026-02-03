<template>
    <q-btn color="primary" icon="fa fa-file-invoice" @click="dialog=true">
        <q-tooltip>Manage record templates</q-tooltip>
    </q-btn>
    <q-btn icon="fa fa-download" class="fa-rotate-180" color="primary" v-if="cfg.permissions.add" @click="inDialog=true">
        <q-tooltip>Import notebooks</q-tooltip>
    </q-btn>
    <record-templates-dialog object-type="sxnotebook.recordversion" v-model="dialog" show-button ></record-templates-dialog>
    <import-notebooks v-model="inDialog"></import-notebooks>
</template>

<script>
    import {ref, inject} from "vue";
    import RecordTemplatesDialog  from "../components/RecordTemplatesDialog";
    import ImportNotebooks from "../components/ImportNotebooks";

    export default {
        inheritAttrs: false,
        components: {RecordTemplatesDialog, ImportNotebooks},
        setup(){
            const dialog = ref(false);
            const cfg = inject("browseCfg");
            const inDialog = ref(false);
            return {dialog, inDialog, cfg}
        }

    }
</script>
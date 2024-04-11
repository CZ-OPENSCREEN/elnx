<template>
    <q-btn color="primary" icon="fa fa-file-invoice" @click="dialog=true" v-if="cfg.permissions.add">
        <q-tooltip>Manage record templates</q-tooltip>
    </q-btn>
    <record-templates-dialog v-model="dialog"></record-templates-dialog>
</template>

<script>
    import {ref, inject} from "vue";
    import RecordTemplatesDialog  from "../components/RecordTemplatesDialog";

    export default {
        inheritAttrs: false,
        components: {RecordTemplatesDialog},
        setup(){
            const dialog = ref(false);
            const cfg = inject("browseCfg");
            return {dialog, cfg}
        }

    }
</script>
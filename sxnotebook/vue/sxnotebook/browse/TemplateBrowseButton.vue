<template>
    <q-btn color="primary" icon="fa fa-file-invoice" @click="dialog=true">
        <q-tooltip>Manage record templates</q-tooltip>
    </q-btn>
    <record-templates-dialog v-model="dialog"></record-templates-dialog>
</template>

<script>
    import {ref} from "vue";
    import RecordTemplatesDialog  from "../components/RecordTemplatesDialog";

    export default {
        inheritAttrs: false,
        components: {RecordTemplatesDialog},
        setup(){
            const dialog = ref(false);
            return {
                dialog
            }

        }

    }
</script>
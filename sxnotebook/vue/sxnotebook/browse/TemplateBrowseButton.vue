<template>
    <q-btn color="primary" icon="far fa-clone" @click="dialog=true">
        <q-tooltip>Manage record templates</q-tooltip>
    </q-btn>
    <q-dialog v-model="dialog">
        <q-card>
            <q-card-section>
                <record-templates></record-templates>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<script>
    import {ref} from "vue";
    import RecordTemplates  from "../components/RecordTemplates";

    export default {
        components: {RecordTemplates},
        inheritAttrs: false,
        setup(){
            const dialog = ref(false);
            return {
                dialog
            }

        }

    }
</script>
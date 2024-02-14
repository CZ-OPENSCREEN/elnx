<template>
    <q-dialog>
        <q-card style="width: clamp(350px, 600px, 90dvw)">
            <dialog-header>Record templates</dialog-header>
            <q-card-section>
                <record-templates v-bind="$attrs"></record-templates>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<script>
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordTemplates  from "./RecordTemplates";

    export default {
        components: {RecordTemplates, DialogHeader},
    }
    
</script>
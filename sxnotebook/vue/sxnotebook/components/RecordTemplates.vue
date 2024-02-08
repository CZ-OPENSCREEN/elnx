<template>
    <div>
        <q-btn label="New template" color="accent" icon="fa fa-plus-circle" @click="newTemplate"></q-btn>
    </div>
    <q-dialog :model-value="dialog && form !== null" @hide="dialog=false" full-height full-width>
        <q-card class="bg-sx-light-gray">
            <record-form
                :form="form" template
                @cancel="dialog=false"
            >
                <template #title>
                    Record template
                </template>
            </record-form>
        </q-card>
    </q-dialog>
</template>

<script>
    import {ref} from "vue";
    import axios from "axios";
    import {urls} from "@screenx/core/utils"
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordForm from "./RecordForm";

    export default {
        components: {RecordForm, DialogHeader},
        inheritAttrs: false,
        setup(props){
            const form = ref(null);
            const dialog = ref(false);

            async function newTemplate(){
                dialog.value = true;
                if(form.value === null){
                    form.value = (await axios.get(await urls("notebook:record-form"))).data.form;
                }
            }

            return {
                newTemplate, form, dialog
            }
        }
    }
</script>
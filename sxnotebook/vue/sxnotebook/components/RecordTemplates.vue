<template>
    <div>
        <q-btn label="New template" color="accent" icon="fa fa-plus-circle" @click="newTemplate"></q-btn>
        <q-list v-if="templates.length">
            <q-item v-for="t in templates">
                <q-item-section>{{t.latest.label}}</q-item-section>
                <q-item-section side>
                    <q-btn flat icon="fa fa-eye" @click="recView=t"></q-btn>
                </q-item-section>
            </q-item>
        </q-list>
    </div>
    <q-dialog :model-value="recView !== null" @hide="recView=null" full-height full-width>
        <q-card>
            <dialog-header>{{recView.latest.label}}</dialog-header>
            <q-card-section>
                <record-wrapper :rec="recView"></record-wrapper>
            </q-card-section>
        </q-card>
    </q-dialog>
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
    import RecordWrapper from "./RecordWrapper";

    export default {
        components: {RecordForm, DialogHeader, RecordWrapper},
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

            async function getTemplateIds(){
                return (await axios.get(await urls("notebook:get-template-ids"))).data.ids;
            }


            async function getTemplates(){
                const ids = await getTemplateIds();

                return (await axios.get(await urls("notebook:get-templates"), {
                    params: {
                        ids
                    }
                })).data.results;
                
            }
            const templates = ref([])
            getTemplates().then(function(t){
                templates.value = t;
            });

            const recView = ref(null)


            return {
                newTemplate, form, dialog, templates, recView
            }
        }
    }
</script>
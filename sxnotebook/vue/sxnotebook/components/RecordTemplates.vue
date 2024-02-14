<template>
    <div>
        <q-btn label="New template" color="sx-dark-green" icon="fa fa-plus-circle" class="fs-08" @click="checkConcept()"></q-btn>
        <q-list v-if="templates.length" separator dense style="border-top: dashed #d2d2d2 1px;" class="q-mt-sm q-pt-sm">
            <q-item v-for="t in templates" class="bg-sx-light-gray" style="padding: 0.5rem 0.75rem">
                <q-item-section class="flex grid-gap-025">
                    <q-item-label class="fw-600 fs-08">
                        {{t.latest.label}}
                    </q-item-label>
                    <q-chip size="xs" text-color="white" class="q-ma-none" :color="t.color" :icon="`fa fa-${t.icon}`" style="width: fit-content;">{{t.type}}</q-chip>
                </q-item-section>
                <q-item-section side >
                    <div class="flex grid-gap-025">
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="far fa-copy" @click="copy(t)" color="primary">
                            <q-tooltip>Clone template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="far fa-edit" color="warning" @click="checkConcept(t)" v-if="t.user==user.pk">
                            <q-tooltip>Edit template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="far fa-eye" color="sx-blue" @click="recView=t">
                            <q-tooltip>Show template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="far fa-trash-alt" color="sx-red" @click="deleteTemplate(t)" v-if="t.user==user.pk">
                            <q-tooltip>Delete template</q-tooltip>
                        </q-btn>
                        <q-btn
                            v-if="useButton" dense padding="0.25rem 0.5rem" size="sm" color="sx-dark-green" icon="fa fa-check" class="q-ml-sm"
                            @click="$emit('useTemplate', t.latest.text)"
                        >
                            <q-tooltip>Use template</q-tooltip>
                        </q-btn>
                    </div>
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
                :form="form" template :revision="revision" :defaults="defaults" :concept="concept"
                @cancel="closeForm(false)" @added="closeForm(true)" @revised="closeForm(true)"
            >
                <template #title>
                    <template v-if="revision">Edit</template><template v-else>Create</template> record template
                </template>
            </record-form>
        </q-card>
    </q-dialog>
</template>

<script>
    import {ref, watch} from "vue";
    import {Dialog, Cookies, Notify} from "quasar";
    import axios from "axios";
    import {urls} from "@screenx/core/utils"
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordForm from "./RecordForm";
    import RecordWrapper from "./RecordWrapper";

    export default {
        components: {RecordForm, DialogHeader, RecordWrapper},
        inheritAttrs: false,
        props: {
            useButton: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["useTemplate"],
        setup(props){
            const form = ref(null);
            const dialog = ref(false);

            watch(dialog, async function(val){
                if(val && !form.value){
                    form.value = (await axios.get(await urls("notebook:record-form"))).data.form;
                }
            });

            // async function newTemplate(){
            //     dialog.value = true;
            //     // if(form.value === null){
            //     //     form.value = (await axios.get(await urls("notebook:record-form"))).data.form;
            //     // }
            // }

            async function getTemplateIds(){
                return (await axios.get(await urls("notebook:get-template-ids"))).data.ids;
            }


            async function getTemplates(){
                const ids = await getTemplateIds();
                const res = (await axios.get(await urls("notebook:get-templates"), {
                    params: {
                        ids
                    }
                })).data.results;
                for(const r of res){
                    let type, icon, color;
                    if(r.latest.public){
                        type = "public";
                        icon = "lock-open";
                        color = "sx-dark-green"
                    }
                    else if(r.latest.user_groups?.length){
                        type = "group";
                        icon = "lock";
                        color = "sx-blue";
                    }
                    else{
                        type = "private";
                        icon = "user-lock";
                        color = "sx-red";
                    }
                    r.type = type;
                    r.icon = icon;
                    r.color = color;
                }
                templates.value = res;
                
            }
            const templates = ref([])
            const revision = ref(null);
            const defaults = ref({});
            const concept = ref(null);
            getTemplates();
            // getTemplates().then(function(t){
            //     templates.value = t;
            // });

            const recView = ref(null);

            // function revise(rec){
            //     checkConcept(rec)
            //     // revision.value = rec;
            //     // dialog.value = true;
            // }

            function copy(rec){
                defaults.value = rec.latest;
                dialog.value = true;
            }

            function closeForm(refresh=true){
                dialog.value = false;
                revision.value = null;
                defaults.value = {};
                if(refresh){
                    getTemplates();
                }
            }

            async function checkConcept(rec=null){
                const params = {template: true};
                if(rec){
                    params["record"] = rec.id;
                }
                // else{
                //     params.project = project.value.id;
                //     params.collection = collection.value?.id;
                // }
                const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
                concept.value = res.result;
                // addRecord.value = rec;
                revision.value = rec;
                dialog.value = true;
                return res.result;
            }

            function deleteTemplate(t){
                Dialog.create({
                    title: "Confirm template deletion",
                    message: "Are you sure you want to delete this template?",
                    cancel: true
                }).onOk(async function(){
                    await axios.delete(
                        await urls("notebook:delete-template", [t.id]),
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    );
                    getTemplates();
                    Notify.create({
                        message: `Template ${t.latest.label} deleted`,
                    })
                });
            }



            return {
                form, dialog, templates, recView, getTemplates, closeForm, revision, defaults, copy, concept, checkConcept,
                user: window.USER, deleteTemplate
            }
        }
    }
</script>
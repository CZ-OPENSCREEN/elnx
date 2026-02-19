<template>
    <screenx-template>
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <div class="flex justify-between q-pb-xs grid-gap-05">
                    <div class="sx-title grid-gap-05">
                        <i class="far fa-sitemap text-sx-dark-green"></i>
                        Ontology settings for {{group.name}}
                    </div>
                    <q-btn href="https://www.ebi.ac.uk/ols4" target="_blank" type="a" icon="far fa-external-link" size="sm" class="fs-08 q-px-sm" color="sx-blue" label="Ontology Lookup Service">
                        <q-tooltip>Our system is using the EBI's Ontology Lookup Service (OLS)</q-tooltip>
                    </q-btn>
                </div>
                <q-card>
                    <div class="bg-sx-light-gray q-pa-sm">
                        <q-tabs
                            id="ontology-tabs"
                            spread
                            class="sx-tabs full-width"
                            active-bg-color='primary' 
                            indicator-color="transparent" 
                            content-class="bg-sx-light-gray d-grid grid-md-col-2"
                            v-model="tab"
                        >
                            <q-tab content-class="row flex items-center q-pa-xs full-width fs-08 grid-gap-05" 
                                name="project_desc">
                                <div class="flex items-center grid-gap-05 fs-09 fw-500">
                                    <q-icon name="far fa-clipboard-list" class="fs-11"></q-icon>
                                    <span class="fs-09">Project description</span>
                                </div>
                            </q-tab>

                            <q-tab content-class="row flex items-center full-width fs-08 grid-gap-05" 
                                name="ontologies">
                                <div class="flex items-center grid-gap-05 fw-500">
                                    <q-icon name="far fa-sitemap" class="fs-11"></q-icon>
                                    <span class="fs-09">Ontologies settings</span>
                                </div>
                            </q-tab>
                        </q-tabs>
                    </div>
                    <q-tab-panels v-model="tab" animated>
                        <q-tab-panel name="project_desc" class="q-pa-none">
                            
                            <div class="sx-hint flex no-wrap items-center q-ma-sm q-pr-xs q-py-sm q-pl-sm fw-500 fs-08 grid-gap-05 shadow-0">
                                <i class="far fa-info-circle fs-1"></i>
                                The selected fields/terms will be used for the project description and can be filled when creating/editing a project.
                            </div>

                            <form @submit.prevent="submit" ref="formRef" class="sx-form">
                                <form-set :form="form" :data="data" :errors="errors">
                                    <template #forms="{formCfg}">
                                        <vue-draggable
                                            handle=".num"
                                            v-model="data"
                                            item-key="_djangoformid"
                                            ghost-class="bg-grey-4"
                                            class="d-grid"
                                            @update="sorted"
                                        >
                                            <template #item="{index}">
                                                <div class="onto-row br-2">
                                                    <onto-def-form
                                                        :to-delete="getDel(index)" :index="index" @remove="remove(index)"
                                                        v-bind="formCfg(index)"
                                                    >
                                                        <template #default="{prefix, toDelete}">
                                                            <input type="hidden" :name="`${prefix}-removed`" value="1" v-if="toDelete">
                                                            <!-- <input type="hidden" :name="`${prefix}-DELETE`" value="1" v-if="toDelete"> -->
                                                        </template>
                                                    </onto-def-form>
                                                </div>
                                            </template>
                                        </vue-draggable>
                                    </template>
                                </form-set>

                                <div class="bg-grey-3 q-pa-sm q-mt-sm flex justify-between grid-gap-05" style="border-top: solid #d2d2d2 1px">
                                    <q-btn icon="fa fa-plus" color="primary" @click="add" label="Add field"></q-btn>
                                    <q-btn type="submit" label="Update" color="sx-dark-green" icon="fas fa-check-circle"></q-btn>
                                </div>
                            </form>
                        </q-tab-panel>
                        <q-tab-panel name="ontologies" class="q-pa-sm">
                            <onto-select :group="group"></onto-select>
                            <!-- <div class="sx-hint flex no-wrap items-center q-ma-sm q-pr-xs q-py-sm q-pl-sm fw-500 fs-08 grid-gap-05 shadow-0">
                                <i class="far fa-info-circle fs-1"></i>
                                For now, you can browse the full list of ontologies at the EBI's Ontology Lookup Service portal. In the upcoming versions of our system, you will be able to browse them here and select a subset of ontologies for your group used within the system by default.
                            </div> -->
                            <!-- <q-btn class="q-ma-sm" size="md" target="_blank" icon="far fa-external-link" color="sx-blue" type="a" href="https://www.ebi.ac.uk/ols4/ontologies" label="Show full list of ontologies (EBI OLS)"></q-btn> -->
                        </q-tab-panel>
                    </q-tab-panels>
                </q-card>
            </div>
        </template>
    </screenx-template>
</template>

<style scoped>
    .onto-row:hover{
        background-color: #f5f5f5;
    }
    .onto-row + .onto-row{
        border-top: dashed #d2d2d2 1px;
        padding-top: 0.5rem;
    }
</style>

<script>
    import {ref, toRefs, computed} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";
    import VueDraggable from "vuedraggable";
    import {formsetValues, DjangoFormSet as FormSet} from "@maddogcz/djangoforms";
    
    import {urls} from "../utils.js";
    import OntoDefForm from "../edit_project/OntoDefForm.vue";
    import OntoSelect from "../edit_project/UsergroupOntologySelect.vue";

    export default {
        props: ["group", "form"],
        components: {FormSet, OntoDefForm, VueDraggable, OntoSelect},
        setup(props){
            const {form, group} = toRefs(props);
            const {data, errors, getData, getErrors} = formsetValues(form);
            const tab = ref('project_desc');

            const initData = {...data.value[data.value.length - 1]};

            function add(){
                errors.value.push({...getErrors()});
                data.value.push({...getData(initData)});
            }

            const toDel = ref(new Set());

            function remove(idx){
                const id = data.value[idx].id;
                if(id){
                    if(toDel.value.has(id)){
                        toDel.value.delete(id)
                    }
                    else{
                        toDel.value.add(id);
                    }
                }
                else{
                    errors.value.splice(idx, 1);
                    data.value.splice(idx, 1);
                }
            }

            function getDel(idx){
                const id = data.value[idx].id;
                if(id){
                    return toDel.value.has(id);
                }
                return false;
            }

            function sorted({oldIndex, newIndex}){
                const errs = [...errors.value];
                const err = errs[oldIndex];
                errs.splice(oldIndex, 1);
                errs.splice(newIndex, 0, err);
                errors.value = errs;
            }

            const formRef = ref(null);

            async function submit(){
                const fd = new FormData(formRef.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("no_success_message", "1")
                const resp = await axios.post(await urls("projects:onto-definition", [group.value.pk]), fd);
                if(resp.data.status){
                    Notify.create({
                        message: resp.data.message,
                        type: "positive",
                    });
                    // window.location.reload();
                }
                else{
                    const errs = [];
                    for(const err of resp.data.form.errors){
                        errs.push(getErrors(err));
                    }
                    errors.value = errs;
                }
            }

            return {
                data, errors, add, remove, submit, formRef, sorted, getDel, tab
            }
        }
    }
</script>
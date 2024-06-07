<template>
    <screenx-template>
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <div class="sx-title fs-15 q-pb-xs grid-gap-05">
                    <i class="far fa-sitemap text-sx-dark-green"></i>
                    Ontology settings for {{group.name}}
                </div>
                <form @submit.prevent="submit" ref="formRef" class="sx-form">
                    <q-card>
                        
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
                                        <div class="onto-row q-pa-md">
                                            <onto-def-form
                                                :to-delete="getDel(index)" :index="index" @remove="remove(index)"
                                                v-bind="formCfg(index)"
                                            >
                                                <template #default="{prefix, toDelete}">
                                                    <input type="hidden" :name="`${prefix}-DELETE`" value="1" v-if="toDelete">
                                                </template>
                                            </onto-def-form>
                                        </div>
                                    </template>
                                </vue-draggable>
                            </template>
                        </form-set>

                        <div class="bg-grey-3 q-pa-sm flex justify-between grid-gap-05">
                            <q-btn icon="fa fa-plus" color="grey-7" @click="add" label="Add field"></q-btn>
                            <q-btn type="submit" label="Update" color="sx-dark-green" icon="fas fa-check-circle"></q-btn>
                        </div>
                    </q-card>

                </form>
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
    import {urls} from "@screenx/core/utils";
    import axios from "axios";
    import {formsetValues, DjangoFormSet as FormSet} from "@maddogcz/djangoforms";
    import OntoDefForm from "../edit_project/OntoDefForm";
    import VueDraggable from "vuedraggable";

    export default {
        props: ["group", "form"],
        components: {FormSet, OntoDefForm, VueDraggable},
        setup(props){
            const {form, group} = toRefs(props);
            const {data, errors, getData, getErrors} = formsetValues(form);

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
                const resp = await axios.post(await urls("projects:onto-definition", [group.value.pk]), fd);
                if(resp.data.status){
                    // Notify.create({
                    //     message: "Cool",
                    //     type: "positive",
                    // })
                    window.location.reload();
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
                data, errors, add, remove, submit, formRef, sorted, getDel
            }
        }
    }
</script>
<template>
    <screenx-template>
        <template #page>
            <div>
                <div class="bg-white q-px-md">
                    <div class="text-h3">
                        Edit project ontology definition for group {{group.name}}
                    </div>
                    <div>
                        <form @submit.prevent="submit" ref="formRef">
                            
                            <form-set :form="form" :data="data" :errors="errors">
                                <template #forms="{formCfg}">
                                    <vue-draggable
                                        handle=".num"
                                        v-model="data"
                                        item-key="_djangoformid"
                                        ghost-class="bg-grey-4"
                                        @update="sorted"
                                    >
                                        <template #item="{index}">
                                            <div>
                                                <onto-def-form
                                                    :to-delete="getDel(index)" :index="index" @remove="remove(index)"
                                                    :fieldsCfg="formCfg(index).fieldsCfg"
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
                            <q-btn flat icon="fa fa-plus" @click="add"></q-btn>
                            <q-btn @click="log" label="LOG"></q-btn>
                            <q-btn type="submit" label="submit" color="accent"></q-btn>
                        </form>
                    </div>
                </div>
            </div>
        </template>
    </screenx-template>
</template>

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
                errors.value.push(getErrors());
                data.value.push(getData(initData));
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
                console.log(toDel.value);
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

            function log(){
                console.log(data.value);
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
                data, errors, add, remove, log, submit, formRef, sorted, getDel
            }
        }
    }
</script>
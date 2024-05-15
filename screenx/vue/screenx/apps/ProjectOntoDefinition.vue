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
                                    <v-draggable
                                        handle=".num"
                                        v-model="data"
                                        item-key="_djangoformid"
                                        ghost-class="bg-grey-4"
                                    >
                                        <template #item="{index}">
                                            <onto-def-form :fields="formCfg(index).fieldsCfg" :index="index" @remove="remove(index)"></onto-def-form>
                                        </template>
                                    </v-draggable>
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
    import {Cookies} from "quasar";
    import {urls} from "@screenx/core/utils";
    import axios from "axios";
    import {formsetValues, DjangoFormSet as FormSet} from "@maddogcz/djangoforms";
    import OntoDefForm from "../edit_project/OntoDefForm";
    import VDraggable from "vuedraggable";

    export default {
        props: ["group", "form"],
        components: {FormSet, OntoDefForm, VDraggable},
        setup(props){
            const {form, group} = toRefs(props);
            const {data, errors, getData, getErrors} = formsetValues(form);

            const initData = {...data.value[data.value.length - 1]};

            function add(){
                errors.value.push(getErrors());
                data.value.push(getData(initData));
            }

            function remove(idx){
                errors.value.splice(idx, 1);
                data.value.splice(idx, 1);
            }

            function log(){
                console.log(data.value);
            }

            const formRef = ref(null);

            async function submit(){
                const fd = new FormData(formRef.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                axios.post(await urls("projects:onto-definition", [group.value.pk]), fd);
            }

            return {
                data, errors, add, remove, log, submit, formRef
            }
        }
    }
</script>
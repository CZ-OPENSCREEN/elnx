<template>
    <screenx-template :page-classes="['row', 'justify-center', 'bg-grey-2']">
        <template #page>
            <div>
                <div class="bg-white q-px-md" :style="{width: '800px'}">
                    <div class="text-h3">
                        Edit project ontology definition for group {{group.name}}
                    </div>
                    <div>
                        <form-set :form="form" :data="data" :errors="errors">
                            <template #forms="formCfg">
                                <v-draggable
                                    v-model="data"
                                    item-key="_djangoformid"
                                    ghost-class="bg-grey-4"
                                >
                                    <template #item="{index}">
                                        
                                        <onto-def-form :cfg="formCfg" :index="idx"></onto-def-form>
                                    </template>
                                </v-draggable>
                                <div v-for="(d, idx) in data">
                                </div>
                                <div class="flex">
                                    <!-- <q-input v-bind="formCfg.fieldsCfg.name"></q-input>
                                    <q-input v-bind="formCfg.fieldsCfg.label"></q-input>
                                    <q-select v-bind="formCfg.fieldsCfg.status"></q-select>
                                    <q-toggle v-bind="formCfg.fieldsCfg.many"></q-toggle> -->
                                </div>
                            </template>
                        </form-set>
                    </div>
                </div>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs, computed} from "vue";
    import {formsetValues, DjangoFormSet as FormSet} from "@maddogcz/djangoforms";
    import OntoDefForm from "../edit_project/OntoDefForm";
    import VDraggable from "vuedraggable";

    export default {
        props: ["group", "form"],
        components: {FormSet, OntoDefForm, VDraggable},
        setup(props){
            const {form} = toRefs(props);
            const {data, errors, getData, getErrors} = formsetValues(form);

            return {
                data, errors
            }
        }
    }
</script>
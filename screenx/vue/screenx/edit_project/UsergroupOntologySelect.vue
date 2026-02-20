<template>
     <ontology-list v-if="selected"
        flat title="Select ontologies" :selected-ids="modelValue || selected" @update:selected-ids="update"
     >
         <template #top-right v-if="!noSaveButton">
            <div class="q-gutter-md flex items-center">
                 <q-btn label="Save" color="accent" icon="fa fa-check-circle" @click="submit"></q-btn>
            </div>
         </template>
     </ontology-list>
</template>

<style scoped>
    .text-wrap{
        white-space: normal;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs} from "vue";
    import {Cookies, Notify} from "quasar";
    import {urls} from "@screenx/core/utils.js";
    import OntologyList from "@screenx/ontology/components/OntologyList.vue";

    export default {
        props: {
            group: Object,
            noSaveButton: {
                type: Boolean,
                default: false,
            },
            modelValue: Array,
        },
        emits: ["update:modelValue"],
        components: {OntologyList},
        setup(props, {emit}){
            const {group, modelValue} = toRefs(props);
            const selected = ref(null);
            (async function(){
                if(!modelValue.value){
                    selected.value = (await axios.get(await urls("projects:onto-group-ontologies", [group.value.id]))).data.results;
                    emit("update:modelValue", selected.value);
                }
                else{
                    selected.value = modelValue.value;
                }
            })()

            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("ontologies", JSON.stringify(selected.value));
                const resp = (await axios.post(await urls("projects:onto-group-ontologies", [group.value.id]), fd)).data;
                let type, message;
                if(resp.status){
                    type = "positive";
                    message = "Ontology settings updated";
                }
                else{
                    type = "negative";
                    message = resp.error;
                }
                Notify.create({type, message});
            }

            function update(vals){
                console.log("yo", vals);
                emit("update:modelValue", vals);
                selected.value = vals;
            }

            return {submit, selected, update}
        }
    }
</script>
<template>
     <ontology-list v-if="selected"
        flat title="Select ontologies" v-model:selected-ids="selected"
     >
         <template #top-right>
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
    import {urls} from "@screenx/core/utils";
    import OntologyList from "@screenx/ontology/components/OntologyList";

    export default {
        props: ["group"],
        components: {OntologyList},
        setup(props){
            const {group} = toRefs(props);
            const selected = ref(null);
            (async function(){
                selected.value = (await axios.get(await urls("projects:onto-group-ontologies", [group.value.pk]))).data.results;
            })()

            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("ontologies", JSON.stringify(selected.value));
                const resp = (await axios.post(await urls("projects:onto-group-ontologies", [group.value.pk]), fd)).data;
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

            return {submit, selected}
        }
    }
</script>
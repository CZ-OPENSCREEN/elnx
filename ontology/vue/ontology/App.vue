<template>
    <screenx-template>
        <template #page>
            <div class="q-pa-sm">
                <!-- <div>
                    <ontology-select-ols ontology="bao" label="Test"></ontology-select-ols>
                </div> -->
                <div>
                    <ontology-select
                        ols v-model="model" :ontology="['bao', 'ncbitaxon']" label="Test Yo"
                        :subset='["http://www.bioassayontology.org/bao#BAO_0000074", "http://purl.obolibrary.org/obo/NCBITaxon_314295"]'
                    />
                </div>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    import OntologySelectOls from "./components/OntologySelectOls.vue";
    import OntologySelect from "./components/OntologySelect.vue";

    import {ref} from "vue";

    export default {
        components: {OntologySelectOls, OntologySelect},
        setup(){
            return {
                model: ref([]),
            }
        }
    }
</script>

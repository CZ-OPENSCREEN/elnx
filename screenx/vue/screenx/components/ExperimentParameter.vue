<template>
    <q-field :label="modelValue.name" stack-label>
        <template v-slot:control>
            <span v-if="!modelValue.iri" ><i class="far fa-edit"></i>{{modelValue.label}}</span>
            <a v-if="modelValue.iri" :href="'/ontology/'+modelValue.ontology+'/term?node_id='+encodeURIComponent(modelValue.iri)">{{modelValue.label}}</a>
            <ontology-node v-if="modelValue.iri && showOntology && node" :modelValue="node" />
        </template>
        <template v-slot:append>
            <q-icon v-if="modelValue.iri" @click="show()" :name="icon()" />
            <q-icon @click="$emit('deleteValue', modelValue)" name="fa fa-times" />
        </template>
    </q-field>
</template>

<script type="text/javascript">
    import { ref } from 'vue';
    import axios from "axios";
    import OntologyNode from "@screenx/core/components/OntologyNode";
    
    export default {

        props: ["modelValue"],
        components: {OntologyNode},
        emits: ["deleteValue"],

        setup(props, context) {

                const showOntology = ref(false);

                const node = ref(null);

                let tried = false;
        
                const load = async () => {
                    console.log(props.modelValue);
                    const res = await axios.get(`/ontology/${props.modelValue.ontology}/term`, {
                        params: {
                            node_id: props.modelValue.iri,
                        }
                    });
                    node.value = res.data;
                    tried = true;
                    console.log(node.value);
                };

                const show = () => {
                    if (!tried && !node.value) {
                        load({node: props.modelValue.iri, ontology: props.modelValue.ontology});
                    }
                    showOntology.value = !showOntology.value;
                    console.log(showOntology.value);
                };

                const icon = () => {
                    if (showOntology.value) {
                        return "fas fa-caret-up"
                    } else {
                        return "fas fa-caret-down"
                    }
                };
            return {
                node,
                show,
                showOntology,
                icon
            };
        }
    }


</script>
<template>
    <q-select
        :options="options" @filter="search" use-chips use-input multiple
        v-model="value" option-value="iri" options-dense
    ></q-select>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs} from "vue";
    import {urls} from "@screenx/core/utils";

    export default {
        props: ["ontology"],
        setup(props){
            const {ontology} = toRefs(props);
            const options = ref([]);
            const value = ref([]);
            // const loading = ref(false);
            async function search(val, update, abort){
                if(val){
                    console.log(val);
                    // loading.value = true;
                    const resp = await axios.get(await urls("ontology:ols-search"), {
                        params: {
                            ontology: ontology.value,
                            q: val,
                        }
                    });
                    update(()=>{
                        options.value = resp.data.results || [];
                    });
                    // loading.value = true;
                }
                else{
                    abort();
                }
            }

            return {
                options, search, value, // loading,
            }
        }
    }
</script>
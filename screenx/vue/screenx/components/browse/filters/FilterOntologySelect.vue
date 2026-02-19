<template>
    <ontology-select
        :label="filter.label"
        use-input
        :ontology="filter.ontology"
        :subset="filter.subset"
        :name="filter.name"
        :maxValues="50"
        :required="true"
        v-model="selected"
        :suggestion="suggestions"
        @blur="blurFn"
        ref="select"
    >

    </ontology-select>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs, watch} from "vue";
    import {escapeHtml} from "@vue/shared";
    import {urls} from "@screenx/core/utils.js";
    import OntologySelect from "../../forms/OntologySelect.vue";

    export default{
        components: {
            OntologySelect
        },
        props: {
            filter: Object,
        },
        emits: ["eval"],
        setup(props, { emit }){
            const {filter} = toRefs(props);
            const selected = ref([]);
            const select = ref(null);

            async function suggestions(name){
                const opts = [];
                const res = (await axios(
                    await urls(filter.value.suggestionUrl),
                    {
                        params: {
                            name
                        }
                    }
                )).data;
                if(res.results.length){
                    for(const {iri, label, cnt} of res.results){
                        let highlightLabel = `${escapeHtml(label)}${iri === null ? ` <b>(custom value)</b>` : ''}`;
                        const opt = {
                            value: iri,
                            label,
                            highlightLabel,
                            count: cnt
                        }
                        if(iri === null){
                            opt.custom = true;
                        }
                        opts.push(opt);
                    }
                }
                return opts;
            }

            function blurFn(){
                emit("eval", {value: selected.value});
            }


            return {
                selected, select, suggestions, blurFn
            }
        },
        async mounted(){
            const fval = this.filter.value;

            if(fval && fval.value && fval.value.constructor === Array){
                // Get proper value if value is set - from local options or from server
                const val = new Set([...fval.value.map(v=>String(v))]);
                if(this.optionsLocal && this.optionsLocal.length){
                    const res = [];
                    for(const ol of this.optionsLocal){
                        if(val.has(String(ol.value))){
                            res.push(ol);
                        }
                    }
                    this.value = res;
                }
                else{
                    const req = await axios.get(this.filter.modelAutocomplete, {
                        params: {
                            model: this.filter.model,
                            pk: [...val],
                        }
                    });

                    this.value = req.data.results.map(r=>{
                        return {
                            value: r.pk,
                            label: r._label,
                        }
                    });
                }
            } else{
                this.value = [];
            }

        }

    }
</script>

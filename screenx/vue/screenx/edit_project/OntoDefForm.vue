    <template>
    <div class="flex items-center justify-between grid-gap-05 no-wrap q-pa-md onto-def-form" :class="{'bg-sx-light-red': toDelete}">
        <div class="flex grid-gap-05 items-center">
            <q-avatar color="primary" size="md" class="fw-600 text-white num">{{index+1}}</q-avatar>
            <input type="hidden" :name="fieldsCfg.id.name" :value="fieldsCfg.id.value" v-if="fieldsCfg.id.value">
            <input type="hidden" :name="fieldsCfg.num.name" :value="index + 1">
            
            <q-input dense v-bind="fieldsCfg.label"></q-input>
            <q-select dense v-bind="fieldsCfg.status"></q-select>

            <input type="hidden" :name="fieldsCfg.ontology.name" :value="fieldsCfg.ontology.modelValue">
            <ontology-autocomplete
                dense :label="fieldsCfg.ontology.label" class="onto-select" :model-value="ontVal"
                @update:model-value="updateOntVal"
            />
            <input type="hidden" :name="fieldsCfg.children_of.name" :value="fieldsCfg.children_of.modelValue">
            <q-select
                dense
                :disable="ontVal.length==0" multiple use-input use-chips :label="fieldsCfg.children_of.label" class="onto-select"
                :model-value="choVal" @update:model-value="updateChildrenOf" @filter="searchChildren" :options="choOpts"
            >
                 <template #option="{itemProps, label, opt}">
                    <q-item v-bind="itemProps">
                        <q-item-section>
                            <div v-html="opt.highlightLabel || label"></div> <!-- TODO: should this be raw HTML? -->
                        </q-item-section>
                        <q-item-section side top class="q-gutter-y-xs">
                            <q-badge color="primary" v-if="opt.count">{{opt.count}}x</q-badge>
                            <q-badge color="accent" v-if="opt.ontology">{{opt.ontology}}</q-badge>
                            <q-badge color="secondary" v-if="opt.obo_id">{{opt.obo_id}}</q-badge>
                        </q-item-section>
                    </q-item>
                </template>
                <q-tooltip>Select only from specified branches of the ontologies</q-tooltip>
            </q-select>
            <q-btn class="q-py-none q-pl-xs" color="primary">
                <q-toggle v-bind="fieldsCfg.many" color="sx-green"></q-toggle>
                <q-tooltip>Multiple values can be selected</q-tooltip>
            </q-btn>

        </div>

        <slot :prefix="prefix" :to-delete="toDelete"></slot>

        <q-btn icon="fa fa-times" dense :color="'sx-red'" @click="$emit('remove');">
            <q-tooltip>Remove</q-tooltip>
        </q-btn>
    </div>
</template>

<style>
    .onto-def-form .onto-select{
        max-width: 300px;
    }
</style>

<style scoped>
    .num{
        /*font-size: 2em;
        margin-right: 1em;*/
        cursor: n-resize;
    }

    .q-select{
        min-width: 100px;
    }

    .onta{
        text-decoration: none;
    }
</style>

<script>
    import axios from "axios";
    import {urls} from "@screenx/core/utils.js";
    import {serviceOntologyHref} from "@screenx/ontology/components/composables.js";
    import OntologyAutocomplete from "@screenx/ontology/components/OntologyAutocomplete.vue";
    import {ref, toRefs, watch} from "vue";

    // const ontologyNames = ref(new Map());

    export default {
        props: ["cfg", "index", "toDelete", "prefix", "fieldsCfg"],
        emits: ["remove"],
        inheritAttrs: false,
        components: {OntologyAutocomplete},
        setup(props){
            const {fieldsCfg} = toRefs(props);
            // const fields = cfg.value.fieldsCfg;
            const ontOpt = ref([]);
            const ovs = fieldsCfg.value.ontology.modelValue;
            const ontVal = ref([...JSON.parse(ovs || "[]")]);
            const toGet = [];
            // for(const ov of ontVal.value){
            //     if(!ontologyNames.value.has(ov)){
            //         ontologyNames.value.set(ov, {title: "-"});
            //         toGet.push(ov);
            //     }
            // }
            // if(toGet.length){
            //     (async function(){
            //         const resp = await axios.get(await urls("ontology:ols-ontology"), {
            //             params: {
            //                 ontology: toGet.join(",")
            //             }
            //         });
            //         const res = resp.data.ontologies;
            //         for(const k of Object.keys(res)){
            //             ontologyNames.value.set(k, res[k]);
            //         }
            //         // ontologyNames.value.set(ont, resp.data.ontologies[ont]["title"]);
            //     })()
            // }

            const chv = fieldsCfg.value.children_of.modelValue;
            const choVal = ref([]);
            if(chv){
                const chvres = [];
                for(const ch of JSON.parse(chv)){
                    const [iri, label] = ch.split("|");
                    chvres.push({
                        value: iri, label,
                    });
                    choVal.value = chvres;
                }
            }

            const choOpts = ref([]);

            async function searchOntology(val, update, abort){
                if(val.trim().length  < 1){
                    abort();
                    return;
                }
                const resp = await axios.get(await urls("ontology:ols-ontology-search"), {
                    params: {
                        q: val
                    }
                });
                update(()=>{
                    ontOpt.value = resp.data.results;
                });
            }

            function ontoHref(opt){
                const ont = ontologyNames.value.get(opt);
                return serviceOntologyHref(opt);
            }

            function updateOntVal(val){
                ontVal.value = val.map(function(v){
                    if(v.constructor === String){
                        return v;
                    }
                    else{
                        return v.value;
                    }
                });
                return;
                ontVal.value = val.map(function(v){
                    if(v.constructor === Object){
                        if(!ontologyNames.value.has(v.value)){
                            ontologyNames.value.set(v.value, {title: v.label, service: v.service});
                        }
                        v = v.value;
                    }
                    return v;
                });
                fieldsCfg.value.ontology["onUpdate:modelValue"](
                    JSON.stringify(val.map(v=>{
                        return v.constructor === String ? v : v.value;
                    }))
                );
            }

            function updateChildrenOf(val){
                choVal.value = val;
                fieldsCfg.value.children_of["onUpdate:modelValue"](JSON.stringify(
                    val.map(v=>`${v.value}|${v.label}`)
                ));
            }

            async function searchChildren(val, update, abort){
                if(val.length < 2){
                    abort();
                    return;
                }
                const res = await axios.get(await urls("ontology:ols-search"), {
                    params: {
                        ontology: ontVal.value.join(","),
                        q: val,
                        service: "ols",
                    }
                });
                update(()=>{
                    const opts = [];
                    for(const r of res.data.results){
                        opts.push({
                            value: r.iri,
                            highlightLabel: r.highlightLabel || r.label,
                            label: r.label,
                            ontology: r.ontology_name,
                            obo_id: r.obo_id,
                        });
                    }

                    choOpts.value = opts;
                });
            }

            function ontologyLabel(opt){
                if(opt.constructor !== String){
                    opt = opt.label;
                }
                return ontologyNames.value.get(opt)?.title;
            }

            return {
                // ontoHref,
                updateOntVal,
                ontOpt, searchOntology, ontVal,  choVal, choOpts, searchChildren, updateChildrenOf,
                ontologyLabel
            }
        }
    }
</script>

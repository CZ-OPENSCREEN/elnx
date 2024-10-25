    <template>
    <div class="flex items-center justify-between grid-gap-05 no-wrap q-pa-md" :class="{'bg-sx-light-red': toDelete}">
        <div class="flex grid-gap-05 items-center">
            <!-- <div class="num"># {{index + 1}}</div> -->
            <q-avatar color="primary" size="md" class="fw-600 text-white num">{{index+1}}</q-avatar>
            <input type="hidden" :name="fieldsCfg.id.name" :value="fieldsCfg.id.value" v-if="fieldsCfg.id.value">
            <input type="hidden" :name="fieldsCfg.num.name" :value="index + 1">
            
            <q-input dense v-bind="fieldsCfg.label"></q-input>
            <q-select dense v-bind="fieldsCfg.status"></q-select>

            <!-- <input type="hidden" :name="fieldsCfg.service.name" :value="fieldsCfg.service.modelValue"> -->
            
            <input type="hidden" :name="fieldsCfg.ontology.name" :value="fieldsCfg.ontology.modelValue">
            <q-select
                dense
                use-input :label="fieldsCfg.ontology.label" :options="ontOpt" @filter="searchOntology" class="onto-select"
                multiple use-chips :model-value="ontVal" @update:model-value="updateOntVal" :option-label="ontologyLabel"
            >
                <template #option="scope">
                    <q-item v-bind="scope.itemProps">
                        <q-item-section>
                            <q-item-label>{{scope.opt.label}}</q-item-label>
                            <!-- <q-item-label caption class="ellipsis-3-lines">{{scope.opt.description}}</q-item-label> -->
                        </q-item-section>
                    </q-item>
                </template>
            
                <template #selected-item="{opt, index, removeAtIndex}">
                    <q-chip
                        dense @remove="removeAtIndex(index)"
                        removable
                    > 
                        <div class="ellipsis">
                            <a @click.stop="$emit('click', $event)" class="onta" :href="ontoHref(opt)" target="_blank">{{ontologyLabel(opt)}}</a>
                        </div>
                    </q-chip>
                </template>
            </q-select>
            <input type="hidden" :name="fieldsCfg.children_of.name" :value="fieldsCfg.children_of.modelValue">
            <q-select
                dense
                :disable="ontVal.length==0" multiple use-input use-chips :label="fieldsCfg.children_of.label" class="onto-select"
                :model-value="choVal" @update:model-value="updateChildrenOf" @filter="searchChildren" :options="choOpts"
            >
                 <template #option="{itemProps, label, opt}">
                    <q-item v-bind="itemProps">
                        <q-item-section>
                            <div v-html="opt.highlightLabel || label"></div>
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
                <!-- <q-toggle v-bind="fields.take_all" class="fs-08 q-pr-md" color="sx-green"></q-toggle> -->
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

    .onto-select{
        max-width: 300px;
    }
</style>

<script>
    import axios from "axios";
    import {urls} from "@screenx/core/utils";
    import {serviceOntologyHref} from "@screenx/ontology/components/composables";
    import {ref, toRefs, watch} from "vue";

    const ontologyNames = ref(new Map());

    export default {
        props: ["cfg", "index", "toDelete", "prefix", "fieldsCfg"],
        emits: ["remove"],
        inheritAttrs: false,
        setup(props){
            const {fieldsCfg} = toRefs(props);
            // const fields = cfg.value.fieldsCfg;
            const ontOpt = ref([]);
            const ovs = fieldsCfg.value.ontology.modelValue;
            const ontVal = ref([...JSON.parse(ovs || "[]")]);
            const toGet = [];
            for(const ov of ontVal.value){
                if(!ontologyNames.value.has(ov)){
                    ontologyNames.value.set(ov, {title: "-"});
                    toGet.push(ov);
                }
            }
            if(toGet.length){
                (async function(){
                    const resp = await axios.get(await urls("ontology:ols-ontology"), {
                        params: {
                            ontology: toGet.join(",")
                        }
                    });
                    const res = resp.data.ontologies;
                    for(const k of Object.keys(res)){
                        ontologyNames.value.set(k, res[k]);
                    }
                    // ontologyNames.value.set(ont, resp.data.ontologies[ont]["title"]);
                })()
            }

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

            // watch(function(){
            //     return fieldsCfg.value.ontology.modelValue;
            // }, function(val){
            // })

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
                // switch(ont.service){
                //     case "ols":
                //         return `https://www.ebi.ac.uk/ols4/ontologies/${opt}`;
                //         break
                //     case "cellosaurus":
                //         return "https://www.cellosaurus.org";
                //         break;

                // }
            }

            function updateOntVal(val){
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
                ontOpt, searchOntology, ontVal, ontoHref, updateOntVal, choVal, choOpts, searchChildren, updateChildrenOf,
                ontologyLabel
            }
        }
    }
</script>
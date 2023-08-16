<template>
    <q-list bordered>
        <template
            v-for="(field, index) in fields" :key="index"
        >
            <q-expansion-item
                expand-separator
                :label="field.label"
                class="full-width"
                v-model="field.expanded"
            >
                <q-card>
                    <q-card-section class="full-width" v-if="field.expanded">
                        <component :is="field.component" v-bind="field.props" />
                    </q-card-section>
                </q-card>
            </q-expansion-item>
            <q-separator />
        </template>
    </q-list>
</template>

<style scoped>
    .object {
        /*margin-left: 1.5rem;*/
    }

</style>

<script>
import axios from "axios";
import {Cookies} from "quasar";
import qs from "qs";
import {toRefs, ref, watch, computed, onMounted} from "vue";
import BitSet from 'bitset';
import StatPlot from "@screenx/core/components/browse/stats/StatPlot";
import Histogram from "@screenx/core/components/browse/stats/Histogram";
import ChemSpaceComponent from "@screenx/core/components/browse/stats/ChemSpaceComponent";


export default {
    name: "StatisticComponent",
    // components: {StatPlot, Histogram},
    props: [
        "activeIds",
        "statFields",
        "cfg",
        "ids",
        "filters",
    ],
    setup(props) {
        const {cfg, activeIds, statFields, ids, filters} = toRefs(props);
        const sActiveIds = computed(() => {
            return new Set(activeIds.value)
        });

        const sIds = computed(() => {
            return new Set(ids.value)
        });
        // const filters = ref({});

        // function intersection(mySet1, mySet2) {
        //   const intersection = new Set();
        //   for (const x of mySet1) {
        //       if (mySet2.has(x)) {
        //           intersection.add(x);
        //       }
        //   }
        //   return intersection;
        // }

        const filterMap = computed(function(){
            const res = new Map();
            for (const filter of filters.value) {
                res.set(filter.name, filter);
            }
            return res;
        });

        for(const index in statFields.value) {
            let sf = statFields.value[index];
            if(sf.filter && filterMap.value.has(sf.filter)){
                sf = {...filterMap.value.get(sf.filter), ...sf};
                statFields.value[index] = sf;
                // sf.choices = [];
                // getFilter(sf.filter).then((res) => {
                //     sf.choices = res.choices;
                // });
            }
        }

        // async function getBitset(filtername, value) {
        //     console.log("yo");
        //     const params = qs.stringify({
        //         "params": JSON.stringify({value: value}),
        //         "csrfmiddlewaretoken": Cookies.get("csrftoken"),
        //     });
        //     const res = await axios.post(`${cfg.value.urls.filter.replace("0000", filtername)}`, params);
        //     const bfp = new BitSet(res.data.bfp);
        //     return {"bfp": bfp};
        // }

        // function getQueryIds(bfp){
        //     console.log("yo");
        //     const q = new Set();
        //     let queryFp = bfp.clone();

        //     let idx = 0;
        //     for(const b of queryFp){
        //         if(b){
        //             q.add(ids.value[idx]);
        //         }
        //         idx++;
        //     }
        //     return q;
        // }

        // async function getFilter(filter){
        //     const choices = [];

        //     if(filter.type === "select"){
        //         const res = await axios.get(filter.modelAutocomplete, {
        //             params: {
        //                 model: filter.model,
        //                 q: "__GET__",
        //                 get_all: true
        //             }
        //         });
        //         if(res.data){
        //             for(const obj of res.data.results){
        //                 choices.push({
        //                     label: obj._label,
        //                     value: obj.pk,
        //                 });
        //             }
        //         }
        //     }

        //     const promises = [];
        //     for (const choice of choices) {
        //         promises.push(
        //             getBitset(filter.name, [choice.value]).then((res) => {
        //                 choice.ids = getQueryIds(res.bfp)})
        //         );
        //     }

        //     await Promise.all(promises);

        //     return {choices};
        // }

        const expanded = ref(statFields.value.map(f=>false));

        const fields = [];
        for(const sf of statFields.value){
            fields.push({
                stat: sf,
                label: computed(function(){
                    return sf.label || sf.name || 'UNNAMED';
                }),
                component: computed(function(){
                    if(sf.filter){
                        return StatPlot;
                    }
                    else if(sf.type == "histogram"){
                        return Histogram;
                    } else if (sf.type == "chemspace") {
                        return ChemSpaceComponent;
                    } else {
                        throw Error("Unknown statistic component");
                    }
                }),
                props: {
                    stat: sf,
                    activeSet: sActiveIds,
                    cfg: cfg,
                    allSet: sIds,
                    ids: ids,
                },
                expanded: false,
            });
        }

        return {
            filters, /*updateFilters, getFilter, getQueryIds, intersection, */ sActiveIds, sIds, expanded,
            fields: ref(fields),
        };
    },
    // async mounted() {
    //     window.sc = this;
    //     await this.updateFilters();
    // }
}
</script>

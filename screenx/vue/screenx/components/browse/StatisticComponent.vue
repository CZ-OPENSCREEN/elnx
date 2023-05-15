<template>
    <q-list bordered>
        <template v-for="(stat, index) in statFields" :key="index">
            <stat-plot
                   v-if="stat.filter"
                   :stat="stat"
                   :active-set="sActiveIds"
                   :cfg="cfg"
                   :all-set="sIds"
                   :ids="ids"
            />
            <histogram
                    v-else-if="stat.type == 'histogram'"
                    :stat="stat"
                    :active-set="sActiveIds"
                    :cfg="cfg"
                    :all-set="sIds"
                    :ids="ids"
            />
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
import StatPlot from "/src/screenx/components/browse/stats/StatPlot";
import Histogram from "/src/screenx/components/browse/stats/Histogram";


export default {
    name: "StatisticComponent",
    components: {StatPlot, Histogram},
    props: [
        "activeIds",
        "statFields",
        "cfg",
        "ids",
    ],
    setup(props) {
        const {cfg, activeIds, statFields, ids} = toRefs(props);
        const sActiveIds = computed(() => {
            return new Set(activeIds.value)
        });

        const sIds = computed(() => {
            return new Set(ids.value)
        });
        const filters = ref({});

        function intersection(mySet1, mySet2) {
          const intersection = new Set();
          for (const x of mySet1) {
              if (mySet2.has(x)) {
                  intersection.add(x);
              }
          }
          return intersection;
        }

        async function updateFilters() {
            const res = await axios.get(`${cfg.value.urls.getFilters}`, {
                });
            for (const filter of res.data.filters) {
                filters.value[filter.name] = filter;
            }
            for (const index in statFields.value) {
                let sf = statFields.value[index];
                if (sf.filter && sf.filter in filters.value) {
                    sf = {...filters.value[sf.filter], ...sf}
                    statFields.value[index] = sf;
                    sf.choices = [];
                    getFilter(sf.filter).then((res) => {
                        sf.choices = res.choices;
                    });
                }
            }
        }

        async function getBitset(filtername, value) {
            const params = qs.stringify({
                            "params": JSON.stringify({value: value}),
                            "csrfmiddlewaretoken": Cookies.get("csrftoken"),
                        });
            const res = await axios.post(`${cfg.value.urls.filter.replace("0000", filtername)}`, params);
            const bfp = new BitSet(res.data.bfp);
            return {"bfp": bfp};
        }

        function getQueryIds(bfp){
            const q = new Set();
            let queryFp = bfp.clone();

            let idx = 0;
            for(const b of queryFp){
                if(b){
                    q.add(ids.value[idx]);
                }
                idx++;
            }
            return q;
        }

        async function getFilter(filter) {

            const choices = [];

            if (filter.type === "select") {
                const res = await axios.get(filter.modelAutocomplete, {
                    params: {
                        model: filter.model,
                        q: "__GET__",
                        get_all: true
                    }
                });
                if(res.data){
                    for(const obj of res.data.results){
                        choices.push({
                            label: obj._label,
                            value: obj.pk,
                        });
                    }
                }
            }

            const promises = [];
            for (const choice of choices) {
                promises.push(
                    getBitset(filter.name, [choice.value]).then((res) => {
                        choice.ids = getQueryIds(res.bfp)})
                );
            }

            await Promise.all(promises);

            return {choices};
        }

        const numbers = computed(() => {
            const res = {};
            console.log(Object.keys(filters.value));
            for (const filtername of Object.keys(filters.value)) {
                const filter = filters.value[filtername];
                res[filtername] =  {label: filter.label, choices: []};
                for (const choice of filter.choices) {
                    //console.log(choice.ids);
                    res[filtername].choices.push({label: choice.label, ids: intersection(choice.ids, sActiveIds.value)});
                }
            }
            return res;
        });

        onMounted(() => {

        });

        return {filters, updateFilters, getFilter, getQueryIds, intersection, sActiveIds, numbers, sIds};
    },
    async mounted() {
        window.sc = this;
        await this.updateFilters();
    }
}
</script>

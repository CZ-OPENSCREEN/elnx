<template>
    <q-list bordered>
        <template v-for="(filter, index) in filterList" :key="index">
            <stat-plot
                   :filter="filter"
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
import {toRefs, ref, watch, computed} from "vue";
import BitSet from 'bitset';
import StatPlot from "/src/screenx/components/browse/stats/StatPlot";


export default {
    name: "StatisticComponent",
    components: {StatPlot},
    props: [
        "activeIds",
        "filterList",
        "cfg",
        "ids",
    ],
    setup(props) {
        const {cfg, activeIds, filterList, ids} = toRefs(props);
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
            filters.value = {};
            for (const filter of filterList.value) {
                if (filter.name) {
                    filters.value[filter.name] = {...filter, choices: []};
                    getFilter(filter).then((res) => {
                        filters.value[filter.name].choices = res.choices;
                    });
                } else {
                    // console.log(filter);
                }
            }
        }

        watch(
            () => filterList,
            () => {
                //updateFilters()
            },
            {deep: true}
        );

        //updateFilters();

        async function getFilters() {
            const res = await axios.get(`${cfg.value.urls.getFilters}`, {
                });
            return res.data;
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

        return {filters, getFilters, getFilter, getQueryIds, intersection, sActiveIds, numbers, sIds};
    },
    mounted() {
        window.sc = this;
    }
}
</script>

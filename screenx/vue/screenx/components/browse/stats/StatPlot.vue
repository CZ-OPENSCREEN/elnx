<template>
    <div>
        <!--{{filter.label}} <q-btn :icon="`fa ${opened?'fa-caret-up':'fa-caret-down'}`" @click="open();"></q-btn>
        <template v-for="(choice, index) in choices" :key="index">
            <div v-if="numbers[index].size">{{choice.label}} {{numbers[index].size}}</div>

        </template>
        <div style="height: 300px" v-if="opened">
            <e-charts :option="options" />
        </div-->
    <q-expansion-item

        expand-separator
        :label="filter.label"
        class="full-width"
        @show="open"
        @after-show="expanded=true"
        @hide="expanded=false"
    >
        <q-card>
            <q-card-section class="full-width">
                <div  class="plot-section">
                    <e-charts :option="options" v-if="expanded"></e-charts>
                </div>
            </q-card-section>
        </q-card>
    </q-expansion-item>
    </div>

</template>

<style scoped>
    .object {
        /*margin-top: 1.5rem;*/
        /*border-top: solid var(--sx-dark-gray) 3px;*/
    }

    .plot-section {
        height: 300px;
        width: 800px;
    }

</style>

<script>
import ECharts from 'vue-echarts'
import { use } from "echarts/core"

// import ECharts modules manually to reduce bundle size
import {
  CanvasRenderer
} from 'echarts/renderers'
import {
  PieChart
} from 'echarts/charts'
import {
    GridComponent,
    TooltipComponent,
    TitleComponent
} from 'echarts/components'

use([
    CanvasRenderer,
    PieChart,
    GridComponent,
    TooltipComponent,
    TitleComponent
])


import {ref, toRefs, onMounted, computed} from "vue";
import axios from "axios";
import qs from "qs";
import {Cookies} from "quasar";
import BitSet from "bitset";

export default {
    name: "StatPlot",
    props: ["filter", "activeSet", "cfg", "allSet", "ids"],
    components: {ECharts},
    setup(props) {
        const {filter, activeSet, cfg, allSet, ids} = toRefs(props);
        const expanded = ref(false);
        const loaded = ref(false);
        const choices = ref([]);

        async function getBitset(filtername, value) {
            const params = qs.stringify({
                "params": JSON.stringify({value: value}),
                "csrfmiddlewaretoken": Cookies.get("csrftoken"),
            });

            const res = await axios.post(`${cfg.value.urls.filter.replace("0000", filtername)}`, params);
            const bfp = new BitSet(res.data.bfp);
            return {"bfp": bfp};
        }


        function getQueryIds(bfp) {
            const q = new Set();
            let queryFp = bfp.clone();

            let idx = 0;
            for (const b of queryFp) {
                if (b) {
                    q.add(ids.value[idx]);
                }
                idx++;
            }
            return q;
        }

        async function getFilter() {
            const chs = [];
            if (filter.value.type === "select") {
                const res = await axios.get(filter.value.modelAutocomplete, {
                    params: {
                        model: filter.value.model,
                        q: "__GET__",
                        get_all: true
                    }
                });

                if (res.data) {
                    for (const obj of res.data.results) {
                        chs.push({
                            label: obj._label,
                            value: obj.pk,
                        });
                    }
                }
            }

            const promises = [];
            for (const choice of chs) {
                promises.push(
                    getBitset(filter.value.name, [choice.value]).then((res) => {
                        choice.ids = getQueryIds(res.bfp)
                    })
                );
            }
            await Promise.all(promises);
            return chs;
        }


        async function getChoices() {
            getFilter().then((res) => {
                choices.value = res;
            });
        }

        function intersection(mySet1, mySet2) {
          const intersection = new Set();
          for (const x of mySet1) {
              if (mySet2.has(x)) {
                  intersection.add(x);
              }
          }
          return intersection;
        }

        const numbers = computed(() => {
            const chs = [];
            //allSet.value.size;
            for (const choice of choices.value) {

                if (choice.ids) {
                    chs.push(intersection(choice.ids, activeSet.value));
                } else {
                    chs.push(new Set());
                }
            }
            return chs;
        });

        const options = computed(()=>{
            const values = [];
            for (const choice of choices.value) {
                const inter = intersection(choice.ids, activeSet.value).size
                if (inter > 0) {
                    values.push({
                        value: inter,
                        name: choice.label,
                    });
                }
            }


            return {
              /*title: {
              },*/
              tooltip: {

              },
              /*legend: {
                orient: 'vertical',
                left: 'left'
              },*/
              series: [
                {

                  type: 'pie',
                  //radius: '50%',
                  data: values,

                  emphasis: {
                    itemStyle: {
                      shadowBlur: 10,
                      shadowOffsetX: 0,
                      shadowColor: 'rgba(0, 0, 0, 0.5)'
                    }
                  }
                }
              ]
            }
        });

        async function open() {
            if (!loaded.value) {
                loaded.value = true;
                await getChoices();
            }
        }

        return {choices, expanded, numbers, options, loaded, open};
    },
}
</script>

<template>
    <div class="plot-section">
        <e-charts :option="options" v-if="options !== null"></e-charts>
    </div>
    <!-- 
    <div>
        <q-expansion-item
            expand-separator
            :label="name"
            class="full-width"
            @show="open"
            @after-show="expanded=true"
            @hide="expanded=false"
        >
            <q-card v-if="">
                <q-card-section class="full-width">
                </q-card-section>
            </q-card>
        </q-expansion-item>
    </div> -->

</template>

<style scoped>

    .plot-section {
        height: 300px;
        width: 800px;
    }

</style>

<script>
import { EnhancedSet as ESet } from '@datastructures-js/set';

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
    props: ["stat", "activeSet", "cfg", "allSet", "ids"],
    components: {ECharts},
    setup(props) {

        const {stat, activeSet, cfg, allSet, ids} = toRefs(props);
        const activeESet = computed(function(){
            return new ESet([...activeSet.value]);
        })
        const expanded = ref(false);
        const loaded = ref(false);
        const choices = ref([]);

        const name = computed(()=>{
            return stat.value?.name || stat.value?.filter || "UNNAMED";
        })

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

            if (stat.value.modelAutocomplete) {
                const res = await axios.get(stat.value.modelAutocomplete, {
                    params: {
                        model: stat.value.model,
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
                const promises = [];
                for (const choice of chs) {
                    promises.push(
                        getBitset(stat.value.filter, [choice.value]).then((res) => {
                            choice.ids = getQueryIds(res.bfp)
                        })
                    );
                }
                await Promise.all(promises);

            } else if (stat.value.model == "boolean") {
                chs.push(
                    {
                        label: "True",
                        value: true,
                    }
                );
                chs.push(
                    {
                        label: "False",
                        value: false,
                    }
                );
                const promises = [];
                for (const choice of chs) {
                    promises.push(
                        getBitset(stat.value.filter, choice.value).then((res) => {
                            choice.ids = getQueryIds(res.bfp)
                        })
                    );
                }
                await Promise.all(promises);
            } else {
                throw Error("Unknown filter type");
            }


            return chs;
        }


        async function getChoices() {
            getFilter().then((res) => {
                choices.value = res;
            });
        }

        // function intersection(mySet1, mySet2) {
        //   const intersection = new Set();
        //   for (const x of mySet1) {
        //       if (mySet2.has(x)) {
        //           intersection.add(x);
        //       }
        //   }
        //   return intersection;
        // }

        const numbers = computed(() => {
            const chs = [];
            //allSet.value.size;
            for (const choice of choices.value) {

                if (choice.ids) {
                    // chs.push(intersection(choice.ids, activeSet.value));
                    chs.push(choice.ids.intersect())
                } else {
                    chs.push(new ESet());
                }
            }
            return chs;
        });

        const options = computed(()=>{
            if(choices.value.length == 0){
                return null;
            }
            const values = [];
            for (const choice of choices.value) {
                // const inter = intersection(choice.ids, activeESet.value).size
                const inter = new ESet(choice.ids).intersect(activeESet.value).size;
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

        // async function open() {
        //     if (!loaded.value) {
        //         await getChoices();
        //         loaded.value = true;
        //     }
        // }

        getChoices();

        return {name, choices, expanded, numbers, options, loaded, open, getChoices, getFilter};
    },
    mounted() {
        window.sp = this;
    }
}
</script>

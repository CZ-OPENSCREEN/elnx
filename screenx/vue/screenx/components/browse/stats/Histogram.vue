<template>
    <div class="plot-section">
        <e-charts :option="options" v-if="options !== null"></e-charts>
    </div>
    <!-- <div>
        <q-expansion-item
            expand-separator
            :label="name"
            class="full-width"
            @show="open"
            @after-show="expanded=true"
            @hide="expanded=false"
        >
            <q-card>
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
import ECharts from 'vue-echarts'
import { use } from "echarts/core"

// import ECharts modules manually to reduce bundle size
import {
  CanvasRenderer
} from 'echarts/renderers'
import {
  PieChart, BarChart
} from 'echarts/charts'
import {
    GridComponent,
    TooltipComponent,
    TitleComponent
} from 'echarts/components'

import ecStat from 'echarts-stat';

use([
    CanvasRenderer,
    PieChart,
    BarChart,
    GridComponent,
    TooltipComponent,
    TitleComponent
])


import {ref, toRefs, onMounted, computed} from "vue";
import axios from "axios";

export default {
    name: "StatHistogram",
    props: ["stat", "activeSet", "cfg", "allSet", "ids"],
    components: {ECharts},
    setup(props) {

        const {stat, activeSet, cfg, allSet, ids} = toRefs(props);
        const expanded = ref(false);
        const loaded = ref(false);
        const data = ref([]);

        // const name = computed(()=>{
        //     return stat.value?.name || stat.value?.filter || "UNNAMED";
        // })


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
            const d = [];
            if(data.value.length == 0){
                return d;
            }
            for(const idx in ids.value){
                if (activeSet.value.has(ids.value[idx])) {
                    d.push(data.value[idx]);
                }
                //d[ids.value[idx]] = data.value[idx];
            }
            return d;
        });

        const bins = computed(() => {
            if(numbers.value.length > 0) {
                return ecStat.histogram(numbers.value);
            }
           return null;
        });

        const options = computed(()=>{
            if(bins.value === null){
                return null;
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
                xAxis: {
                    type: "category",
                    data: bins.value.bins.map((x) => {
                      return `${x.x0}-${x.x1}`
                    }
                  )
                },
                yAxis: {
                    type: 'value'
                  },
              series: [
                {

                  type: 'bar',
                  //radius: '50%',
                  data: bins.value.bins.map((x) => {
                      return {
                            value: x.sample.length,
                            name: `${x.x0}-${x.x1}`}
                      }
                  ),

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
        //         const res = await axios.get(stat.value.url);
        //         data.value = res.data.data;
        //         loaded.value = true;
        //     }
        // }

        axios.get(stat.value.url).then(function(res){
            data.value = res.data.data;
        });

        return {
            data, expanded, numbers, options, loaded, open, ecStat,
            // name,
        };
    },
    mounted() {
        window.sp = this;
        window.ecStat = ecStat;
    }
}
</script>

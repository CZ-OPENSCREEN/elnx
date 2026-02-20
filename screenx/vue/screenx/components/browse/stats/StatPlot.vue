<template>
    <div class="plot-section">
        <e-charts :option="options" v-if="options !== null"></e-charts>
    </div>
</template>

<style scoped>

    .plot-section {
        height: 300px;
        width: 800px;
    }

</style>

<script>
// import { EnhancedSet as ESet } from '@datastructures-js/set';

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

import {ref, toRefs, computed} from "vue";
import axios from "axios";
import {urls} from "@screenx/core/utils.js";

export default {
    name: "StatPlot",
    props: ["stat", "activeSet", "cfg"],
    components: {ECharts},
    setup(props) {

        const {stat, activeSet, cfg} = toRefs(props);
        const activeESet = computed(function(){
            return new Set([...activeSet.value]);
        })
        const choices = ref([]);

        const options = computed(()=>{
            if(choices.value.length == 0){
                return null;
            }
            const values = [];
            for (const choice of choices.value) {
                const inter = new Set(choice.ids).intersection(activeESet.value).size;
                if (inter > 0) {
                    values.push({
                        value: inter,
                        name: choice.label,
                    });
                }
            }


            return {
              tooltip: {

              },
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

        async function getChoices(){
            choices.value = (await axios(
                await urls(`${cfg.value.appNamespace}:get-options-sets`, [stat.value.filter])
            )).data.options;
        }

        getChoices();

        return {choices, options};
    },
    mounted() {
        window.sp = this;
    }
}
</script>

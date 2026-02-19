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
import {toRefs, ref, computed, onMounted, watch} from "vue";
import StatPlot from "@screenx/core/components/browse/stats/StatPlot.vue";
import Histogram from "@screenx/core/components/browse/stats/Histogram.vue";
// import ChemSpaceComponent from "@screenx/core/components/browse/stats/ChemSpaceComponent.vue";
import axios from "axios";

export default {
    name: "StatisticComponent",
    props: [
        "activeIds",
        "statUrl",
        "cfg",
        "ids",
        "filters",
    ],
    setup(props) {
        const {cfg, activeIds, statUrl, ids, filters} = toRefs(props);
        const sActiveIds = computed(() => {
            return new Set(activeIds.value)
        });

        const statFields = ref([]);

        onMounted(async () => {
            const res = await axios.get(statUrl.value, {
                    params: {

                    }
                });
            statFields.value = res.data.stat_fields;
        });

        const sIds = computed(() => {
            return new Set(ids.value)
        });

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
            }
        }

        const fields = ref([]);

        watch(statFields, (newVal, oldVal) => {
            fields.value = [];
            for(const sf of statFields.value){
                const component = (() => {
                        if(sf.filter){
                            return StatPlot;
                        } else if(sf.type == "histogram"){
                            return Histogram;
                        // } else if (sf.type == "chemspace") {
                        //     return ChemSpaceComponent;
                        } else {
                            throw Error("Unknown statistic component");
                        }
                    })();
                fields.value.push({
                    stat: sf,
                    label: sf.label || sf.name || 'UNNAMED',
                    component: component,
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

        })


        return {
            sActiveIds, sIds, fields, statFields
        };
    },
}
</script>

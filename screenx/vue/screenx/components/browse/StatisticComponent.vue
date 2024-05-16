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
import {toRefs, ref, computed} from "vue";
import StatPlot from "@screenx/core/components/browse/stats/StatPlot";
import Histogram from "@screenx/core/components/browse/stats/Histogram";
import ChemSpaceComponent from "@screenx/core/components/browse/stats/ChemSpaceComponent";

export default {
    name: "StatisticComponent",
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

        const expanded = ref(statFields.value.map(()=>false));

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
                    } else if(sf.type == "histogram"){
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
            sActiveIds, sIds, expanded, fields: ref(fields),
        };
    },
}
</script>

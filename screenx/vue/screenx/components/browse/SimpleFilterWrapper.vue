<template>
    <q-card class="card">
        <q-card-section class="label">
            {{label}}
        </q-card-section>
        <q-card-section class="value">
            <slot>
                <component @eval="$emit('eval', name, $event)" :is="filterTypes[type]" :filter="filter"></component>
            </slot>
        </q-card-section>
    </q-card>
</template>

<style scoped>
    .label{
        font-weight: bold;
        padding: 10px;
    }

    .value{
        padding: 10px;
        padding-top: 0px;
    }

    .card{
        width: 250px;
    }
</style>

<script>
    // import {BROWSE_FILTER_TYPES} from "../../config/filters";
    import BrowseConfig from "@screenx/core/config/browse.js";
    import {defineAsyncComponent} from "vue";

    export default {
        props: ["name", "label", "type", "filter"],
        emits: ["eval"],
        setup(){
            const filterTypes = {};
            for(const f of Object.keys(BrowseConfig.filters)){
                filterTypes[f] = defineAsyncComponent(()=>BrowseConfig.filters[f]);
            }
            return {
                filterTypes
            }
        }
    }
</script>
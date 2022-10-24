<template>
    <q-card class="card">
        <q-card-section class="label">
            {{label}}
        </q-card-section>
        <q-card-section class="value">
            <slot>
                <component @eval="$emit('eval', name, $event)" :is="`filter-${type}`" :filter="filter"></component>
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
    import FilterStr from "./filters/FilterStr";
    import FilterNum from "./filters/FilterNum";
    import FilterId from "./filters/FilterId";
    import FilterBool from "./filters/FilterBool";

    export default {
        props: ["name", "label", "type", "filter"],
        emits: ["eval"],
        components: {
            FilterStr,
            FilterNum,
            FilterId,
            FilterBool,
        },
    }
</script>
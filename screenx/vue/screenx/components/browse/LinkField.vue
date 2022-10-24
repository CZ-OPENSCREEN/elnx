<template>
    <q-td :props="props">
        <a :href="props.row.pk" v-bind="$attrs">
            {{props.value}}
        </a>
    </q-td>
</template>

<script>
    export default {
        props: ["props"],
    }
</script>
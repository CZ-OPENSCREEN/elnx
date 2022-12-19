<template>
    <q-td :props="props">
        <a :href="props.value.detail_url" v-bind="$attrs">
            {{props.value.short_name?props.value.short_name:props.value._label}}
        </a>
    </q-td>
</template>

<script>
    export default {
        props: ["props"],
    }
</script>
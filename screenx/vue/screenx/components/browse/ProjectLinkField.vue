<template>
    <q-td :props="props">
        <a :href="props.value.detail_url" v-bind="$attrs">
            {{props.value._label}}
        </a>
    </q-td>
</template>

<script>
    export default {
        props: ["props"],
    }
</script>
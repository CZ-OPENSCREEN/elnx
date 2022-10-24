<template>
    <q-td :props="props">
        {{props.value?._label}}
    </q-td>
</template>

<script>
    export default {
        props: ["props"],
    }
</script>
<template>
    <q-td :props="props" style="white-space: normal;">
        <span v-for="fund in props.value" :key="fund.code">
            #{{fund.code}}
        </span>
    </q-td>
</template>

<script>
export default {
  props: {
    props: Object,
  },
  emits: ["addFilter"],
}
</script>
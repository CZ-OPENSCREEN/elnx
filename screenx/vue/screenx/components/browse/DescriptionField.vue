<template>
    <q-td  class="ellipsis" style="white-space: pre; max-width: 500px;">
        {{props.value}}
    </q-td>
</template>

<script>
export default {
  props: {
    props: Object,
  },
}
</script>
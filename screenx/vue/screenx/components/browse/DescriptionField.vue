<template>
    <q-td  class="text-sx-light-black fs-07 ellipsis" style="white-space: pre; max-width: 300px;">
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
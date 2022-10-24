<template>
    <q-td :props="props" style="white-space: normal;">
        <a href="#" v-for="tag in props.value" :key="tag" @click.prevent="$emit('addFilter', 'tags', {value: [tag]})">
            #{{tag}}
        </a>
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
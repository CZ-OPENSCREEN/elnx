<template>
    <q-td :props="props" style="white-space: normal;">
        <div class="flex grid-gap-01">
            <a href="#" v-for="tag in props.value" :key="tag" @click.prevent="$emit('addFilter', 'tags', {value: [tag]})">
                <q-chip color="primary" clickable text-color="white" dense class="q-ma-none q-pa-sm" size="sm">
                    <i class="fas fa-tag q-mr-xs"></i>
                    {{tag}}
                </q-chip>
            </a>
        </div>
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
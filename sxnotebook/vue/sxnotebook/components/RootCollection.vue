<template>
    <div
        class="cursor-pointer flex grid-gap-05 items-center fs-08 fw-600 w-100 bg-sx-black text-sx-white q-ma-xs q-py-sm q-px-sm"
        style="border-radius: 3px;"
    >
        <slot></slot>
        <div class="flex justify-between no-wrap full-width relative-position">
            <div class="flex grid-gap-05 items-center">
                <q-icon name="sym_o_assignment" class="fs-12 text-sx-green" />
                <div class="ellipsis" style="max-width: 200px">{{ project.name }}</div>
            </div>
            <collection-count v-if="node" :node="node" :supervisor="supervisor"></collection-count>
        </div>
    </div>
</template>

<script>
    import CollectionCount from "./CollectionCount.vue";

    export default {
        props: ["node", "supervisor", "project"],
        components: {CollectionCount},
    }
</script>
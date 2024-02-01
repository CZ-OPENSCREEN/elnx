<template>
    <div
        class="cursor-pointer flex grid-gap-05 items-center fs-08 fw-600 w-100 bg-sx-black text-sx-white q-ma-xs q-py-sm q-px-sm"
        style="border-radius: 3px;"
    >
        <div class="flex justify-between full-width no-wrap relative-position">
            <div class="flex grid-gap-05 items-center full-width">
                <i class="far fa-clipboard-list fs-12 text-sx-green"></i>
                <div class="ellipsis" style="max-width: 75%">{{ project.name }}</div>
            </div>
            <collection-count v-if="projectSummary" :node="projectSummary" :supervisor="supervisor"></collection-count>
        </div>
    </div>
</template>

<script>
    import CollectionCount from "./CollectionCount";

    export default {
        props: ["projectSummary", "supervisor", "project"],
        components: {CollectionCount},
    }
</script>
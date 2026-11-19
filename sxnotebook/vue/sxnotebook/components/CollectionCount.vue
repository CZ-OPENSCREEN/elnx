<template>
    <div class="sx-count flex no-wrap items-center">
        <q-badge color="blue" rounded floating class="fw-600" v-if="supervisor && node.summary?.to_approve > 0">
            {{node.summary.to_approve < 9 ? node.summary.to_approve : '9+'}}
        </q-badge>
        <q-badge color="negative" rounded floating v-else-if="node.has_concept && node.has_concept[0]" />
        <q-badge color="warning" rounded floating v-else-if="node.has_concept && node.has_concept[1]" />
        <q-tooltip>
            Number of records <template v-if="!node.is_leaf_node"> / records in sub-collections</template>
            <template v-if="node.summary && node.summary.deleted > 0"> ({{node.summary.deleted}} hidden)</template>
            <template v-if="supervisor && node.summary?.to_approve">, {{node.summary.to_approve}} record{{node.summary.to_approve > 1 ? 's' : ''}} to be approved</template>
            <template v-if="node.has_concept[0]"> (has concept)</template>
            <template v-if="node.has_concept[1]"> (has revision concept)</template>
        </q-tooltip>
        <q-icon v-if="node.is_leaf_node" name="sym_o_description" class="icon-fill q-mr-xs fs-09 lh-1" color="accent" />
        <span>{{ node.summary ? node.summary.record_count : 0}}</span>
        <template v-if="!node.is_leaf_node">
            <span class="q-px-xs">/</span>
            <span>{{node.subcollectionRecordCount}}</span>
        </template>
    </div>
</template>

<script>

    export default {
        props: ["node", "supervisor"],
    }
</script>

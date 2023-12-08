<template>
    <q-td :props="props">
        <q-btn color="primary" size="sm" dense  type="link" :href="props.row.notebook.url" style="min-width: 50px" class="q-py-sm">
            <i class="far fa-book fs-1 q-mr-sm" :class="props.row.notebook.records > 0 ? 'text-sx-light-green' : 'text-sx-gray'"></i>
            <span class="fw-600 fs-08">{{ props.row.notebook.records }}</span>
            <q-tooltip>Go to project notebook</q-tooltip>
        </q-btn>
    </q-td>
</template>

<script>
    export default {
        props: ["props"]
    }
</script>
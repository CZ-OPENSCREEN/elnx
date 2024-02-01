<template>
    <q-td :props="props">
        <q-btn color="primary" size="sm" dense  type="link" :href="props.row.notebook.url" style="min-width: 100px" class="q-pa-xs q-pr-sm">
            <div class="flex items-center justify-between full-width grid-gap-05 no-wrap">
                <i class="fas fa-book-open fs-1" :class="props.row.notebook.records > 0 ? 'text-sx-green' : 'text-sx-gray'"></i>

                <span class="fw-600 fs-08 flex grid-gap-025 items-center no-wrap">
                    {{ props.row.notebook.records }}
                    <i class="fs-07 far fa-file-alt"></i>
                    /
                    {{ props.row.notebook.collections }}
                    <i class="fs-07 far fa-copy"></i>
                </span>
                
            </div>
            
            <q-tooltip>Go to project notebook</q-tooltip>
        </q-btn>
    </q-td>
</template>

<script>
    export default {
        props: ["props"]
    }
</script>
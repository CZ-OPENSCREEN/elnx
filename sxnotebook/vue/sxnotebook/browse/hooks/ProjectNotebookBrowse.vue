<template>
    <q-td :props="props">
        <q-btn color="primary" size="sm" dense  type="link" :href="props.row.notebook.url" style="min-width: 100px" class="q-pa-xs q-px-sm">
            <div class="flex items-center justify-between full-width grid-gap-05 no-wrap">
                <q-icon name="sym_o_auto_stories" class="fs-1" :class="props.row.notebook.records > 0 ? 'text-sx-green' : 'text-sx-gray'" />

                <span class="fw-600 fs-08 flex grid-gap-025 items-center no-wrap">
                    {{ props.row.notebook.records }}
                    <q-icon name="sym_o_description" class="fs-1" />
                    /
                    {{ props.row.notebook.collections }}
                    <q-icon name="sym_o_content_copy" class="fs-1" />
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

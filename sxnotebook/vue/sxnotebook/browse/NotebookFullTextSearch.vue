<template>
    <div class="q-pa-sm">
        <notebook-search @search-select="navigateToRecord" />
    </div>
</template>

<script setup>
import { safeURI, urls } from '@screenx/core/utils';
import NotebookSearch from '../components/NotebookSearch.vue'

async function navigateToRecord(r) {
    if (r?.rec_id) {
        // urls("notebook:record", { project: r.project_id, record: r.rec_id, version: 'latest' })
        const url = safeURI`/notebook/${r.project_id}/rec-${r.rec_id}/latest`
        window.open(url, '_blank').focus()
    }
}
</script>

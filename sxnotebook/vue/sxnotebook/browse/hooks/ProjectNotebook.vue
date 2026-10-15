<template>
    <q-btn v-if="object.notebook" color="primary" padding="sm" type="link" class="full-width" :href="object.notebook.url">
        <div class="flex justify-between full-width q-pl-sm">
            <div class="flex items-center grid-gap-05">
                <q-icon name="sym_o_book_2" class="fs-12 text-sx-green" />
                Notebook
                <span class="sx-count fs-08 fw-600 bg-sx-light-black lh-1 flex items-center grid-gap-025">
                    {{ object.notebook.records }}
                    <q-icon name="sym_o_description" class="fs-07" />
                    /
                    {{ object.notebook.collections }}
                    <q-icon name="sym_o_content_copy" class="fs-07" />
                </span>
            </div>
            <q-icon name="sym_o_chevron_right" class="fs-15" />
            <q-tooltip>Go to notebook</q-tooltip>
        </div>
    </q-btn>
</template>

<script>
    export default {
        props: ["object"],
    }
</script>
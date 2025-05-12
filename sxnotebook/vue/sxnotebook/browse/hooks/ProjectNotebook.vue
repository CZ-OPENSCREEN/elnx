<template>
    <q-btn v-if="object.notebook" color="primary" padding="sm" type="link" class="full-width" square :href="object.notebook.url">
        <div class="flex justify-between full-width q-pl-sm">
            <div class="flex items-center grid-gap-05">
                <i class="far fa-book fs-12 text-sx-green"></i>
                Notebook
                <span class="sx-count fs-08 fw-600 bg-sx-light-black lh-1 flex items-center grid-gap-025">
                    {{ object.notebook.records }}
                    <i class="fs-07 far fa-file-alt"></i>
                    /
                    {{ object.notebook.collections }}
                    <i class="fs-07 far fa-copy"></i>
                </span>
            </div>
            <i class="fas fa-chevron-right fs-15"></i>
            <q-tooltip>Go to notebook</q-tooltip>
        </div>
    </q-btn>
</template>

<script>
    export default {
        props: ["object"],
        setup(props){
            console.log(props);
        }
    }
</script>
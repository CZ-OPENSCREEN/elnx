<template>
    <q-td :props="props">
        <i v-if="props.value" class="icon fas fa-circle q-mr-sm text-sx-green"></i>
        <i v-else class="icon fas fa-circle q-mr-sm text-sx-gray"></i>
    </q-td>
</template>

<script>
import {ref, toRefs} from "vue";

    export default {
        props: ["props"],
    }
</script>
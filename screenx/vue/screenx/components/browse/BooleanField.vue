<template>
    <q-td :props="props">
        <q-btn
            dense flat
            @click="onClick"
            icon="fas fa-circle"
            :class="`text-sx-${props.value ? 'green' : 'gray'}`"
        />
        <!-- <i v-else class="icon fas fa-circle q-mr-sm text-sx-gray"></i> -->
    </q-td>
</template>

<script>
import {ref, toRefs} from "vue";

    export default {
        props: ["props"],
        emit: ["addFilter"],
        setup(props, {emit}){
            const {props: ps} = toRefs(props);
            function onClick(){
                emit("addFilter", ps.value.col.field, {
                    value: ps.value.value
                });
            }

            return {
                onClick
            }
        }
    }
</script>
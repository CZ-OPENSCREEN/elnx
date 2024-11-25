<template>
    <q-td :props="props">
        {{ props.value.name}}
        <!-- <i v-else class="icon fas fa-circle q-mr-sm text-sx-gray"></i> -->
    </q-td>
</template>

<script>
import {toRefs} from "vue";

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
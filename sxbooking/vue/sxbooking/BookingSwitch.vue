<template>
    <q-btn-group spread v-if="cfgs.length > 1" class="q-mt-sm">
        <q-btn v-for="cfg in cfgs" v-bind="cfg"></q-btn>
    </q-btn-group>
</template>

<script>
import {toRefs, ref} from "vue";

import {urls} from "@screenx/core/utils";

export default {
    props: ["calendars"],
    setup(props){
        const {calendars} = toRefs(props);
        const cfgs = ref([]);
        if(calendars.value){
            for(const [url, label, active] of calendars.value){
                const res = {label};
                if(active){
                    res.color = "accent";
                }
                else{
                    res.type = "a";
                    res.href = url;
                    res.color = "primary";

                }
                cfgs.value.push(res);
            }
        }

        return {cfgs};
    }
}
</script>
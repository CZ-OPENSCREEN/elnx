<template>
    <q-btn-group spread flat v-if="cfgs.length > 1" class="q-mx-md grid-gap-01">
        <q-btn v-for="cfg in cfgs" v-bind="cfg" :icon="cfg.icon"></q-btn>
    </q-btn-group>
</template>

<script>
import {toRefs, ref} from "vue";

import {urls} from "@screenx/core/utils.js";

export default {
    props: ["calendars"],
    setup(props){
        const {calendars} = toRefs(props);
        const cfgs = ref([]);
        const cal2icon = {
            "People": "sym_o_group",
            "Rooms": "sym_o_door_front",
            "Absence": "sym_o_coronavirus",
            "Devices": "sym_o_precision_manufacturing",
            "Events": "sym_o_event_available",
        };
        if(calendars.value){
            for(const [url, label, active] of calendars.value){
                const res = {label};
                if(active){
                    res.color = "sx-dark-green";
                }
                else{
                    res.type = "a";
                    res.href = url;
                    res.color = "primary";

                }
                res.icon = cal2icon[label];
                cfgs.value.push(res);
            }
        }

        return {cfgs};
    }
}
</script>

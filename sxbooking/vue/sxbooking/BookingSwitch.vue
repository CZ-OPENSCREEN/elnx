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
            "People": "fal fa-users",
            "Rooms": "fal fa-door-closed",
            "Absence": "fal fa-head-side-virus",
            "Devices": "fal fa-computer-classic",
            "Events": "fal fa-calendar-check",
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
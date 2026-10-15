<template>
    <q-btn class="q-pa-none" stretch dense color="primary" style="border-radius: 3px !important">
        <q-toggle :model-value="val" @update:model-value="update" color="sx-green" dense :label="label" :icon="icon" left-label class="q-pl-xs q-pr-sm" style="padding: 0.4rem 0.4rem 0.4rem 0.2rem">
            <q-tooltip>{{ tooltip }}</q-tooltip>
        </q-toggle>
    </q-btn>
</template>

<script>
    import {ref, toRefs} from "vue";
    import {Cookies} from "quasar";
    import axios from "axios";
    import {urls} from "../utils.js";

    export default {
        props: {
            model: String,
            pk: [String, Number],
            defaultValue: {
                type: Boolean,
                default: true,
            },
            label: {
                type: String,
                default: null
            },
            icon: {
                type: String,
                default: "sym_o_notifications_active"
            },
            tooltip: {
                type: String,
                default: null
            }
        },
        setup(props){
            const {model, pk, defaultValue} = toRefs(props);
            const val = ref(null);

            (async function(){
                const res = (await axios.get(await urls("object-notifications"), {
                    params: {
                        model: model.value,
                        pk: pk.value,
                    }
                })).data.status;
                val.value = res === null ? defaultValue.value : res;
            }());

            let sent = false;
            async function update(v){
                if(sent){
                    return;
                }
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("model", model.value);
                fd.set("pk", pk.value);
                fd.set("enabled", v ? "1" : "0");
                try{
                    sent = true
                    await axios.post(await urls("object-notifications"), fd);
                    val.value = v;
                }
                finally{
                    sent = false;
                }
            }


            return {
                val, update
            }
        }
    }
</script>

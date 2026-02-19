<template>
    <q-toggle :model-value="val" @update:model-value="update" label="Subscribe" left-label>
        <q-tooltip>Subscribe to project updates</q-tooltip>
    </q-toggle>
</template>

<script>
    import {ref, toRefs} from "vue";
    import {Cookies} from "quasar";
    import axios from "axios";
    import {urls} from "@screenx/core/utils.js";

    export default {
        props: {
            model: String, 
            pk: [String, Number],
            defaultValue: {
                type: Boolean,
                default: true,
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
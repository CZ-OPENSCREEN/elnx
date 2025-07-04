<template>
    <div>
        <q-skeleton style="height: 130px;" v-if="detailsEmpty"></q-skeleton>
        <template v-else>
            
            {{details.label || name}}
            <q-range
                v-if="Object.keys(details).length" :min="Math.floor(details.min)" :max="Math.ceil(details.max)"
                v-model="model" @change="val=>{value=val}" :step="step"
            />
            <div class="row justify-between items-center">
                <q-input
                    type="number" dense label="Min" :model-value="model.min" style="width: 80px"
                    @update:model-value="updateMin" :error-message="minErr" :error="minErr !== null"
                />
                <div>[{{Math.floor(details.min)}} - {{Math.ceil(details.max)}}]</div>
                <q-input
                    type="number" dense label="Max" :model-value="model.max" style="width: 80px"
                    @update:model-value="updateMax" :error-message="maxErr" :error="maxErr !== null"
                />
            </div>
        </template>
    </div>
</template>

<script>
    import {toRefs, ref, computed, watch} from "vue";
    import axios from "axios";
    import {debounce} from "quasar";

    import {hasKey, urls} from "@screenx/core/utils";

    // import {propDetails} from "./utils";

    export default {
        props: ["filter", "cfg"],
        emits: ["eval"],
        setup(props, {emit}){
            const {filter, cfg} = toRefs(props);
            const name = filter.value.value?.name;
            // const name = ref(null);
            const details = ref({});
            const model = ref({});
            const value = ref({});
            if(filter.value.value){
                const v = filter.value.value;
                if(hasKey(v, "min") && hasKey(v, "max")){
                    model.value = {
                        min: v.min,
                        max: v.max,
                    }
                    value.value = {...model.value};
                }
            }

            const step = computed(function(){
                if(Object.keys(details.value).length){
                    if(Number.isInteger(details.value.min) && Number.isInteger(details.value.max)){
                        return 1
                    }
                    else{
                        return 0.1;
                    }
                }
                return 1;
            });

            const filterVal = computed(function(){
                const ret = {
                    min: value.value.min, max: value.value.max,
                }
                if(name){
                    ret.name = name;
                }
                return {
                    name, min: value.value.min, max: value.value.max,
                }
            });

            watch(filterVal, function(){
                emit("eval", filterVal.value);
            }, {deep: true});

            (async function(){
                const res = (
                    await axios.get(
                        await urls(
                            `${cfg.value.appNamespace}:prop-details`,
                            [name || filter.value.name]
                        )
                    )
                ).data;
                model.value = {min: Math.floor(res.min), max: Math.ceil(res.max)};
                value.value = {...model.value};
                details.value = res;
            })()

            const detailsEmpty = computed(function(v){
                return Object.keys(details.value).length == 0;
            });


            // propDetails(name).then((res)=>{
            //     if(Object.keys(model.value).length == 0){
            //         model.value = {min: Math.floor(res.min), max: Math.ceil(res.max)};
            //         value.value = {...model.value};
            //     }
            //     details.value = res;
            //     // emit("eval", filterVal.value);
            // });

            const minErr = ref(null);
            const maxErr = ref(null);

            function updateVal(val, type, err, test){
                val = parseFloat(val);
                if(isNaN(val)){
                    err.value = "Invalid number";
                    return
                }
                if(test(val)){
                    value.value[type] = val;
                    model.value[type] = val;
                    err.value = null;
                }
            }

            function updateMax(val){
                updateVal(val, "max", maxErr, function(val){
                    if(val < value.value.min){
                        maxErr.value = "must by >= min";
                        return false;
                    }
                    return true;
                });
            }

            function updateMin(val){
                updateVal(val, "min", minErr, function(val){
                    if(val > value.value.max){
                        minErr.value = "must by <= max";
                        return false;
                    }
                    return true;
                });
            }

            return {
                // modEval,
                name, details, model, value,
                updateMax: debounce(updateMax, 700), updateMin: debounce(updateMin, 700),
                minErr, maxErr, step, detailsEmpty
            }
        }

    }
</script>
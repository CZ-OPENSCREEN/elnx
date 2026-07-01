<template>
    <div>
        <slot>
            <span class="fs-08 text-primary fw-500">{{details.label || name}}</span>
        </slot>
        <q-skeleton style="height: 130px;" v-if="detailsEmpty"></q-skeleton>
        <template v-else>
            <q-range
                v-if="Object.keys(details).length" :min="Math.floor(details.min)" :max="Math.ceil(details.max)"
                v-model="model" @change="val=>{value=val}" :step="step" stack-label
                :bottom-slots="false"
            />
            <div class="row justify-between items-center">
                <q-input
                    outlined
                    type="number" dense label="Min" :model-value="model.min" style="width: 80px" class="fs-08"
                    @update:model-value="updateMin" :error-message="minErr" :error="minErr !== null" stack-label
                />
                <div class="text-italic fs-07 fw-500 text-primary">[{{Math.floor(details.min)}} - {{Math.ceil(details.max)}}]
                    <q-tooltip>Value range</q-tooltip>
                </div>
                <q-input
                    outlined
                    type="number" dense label="Max" :model-value="model.max" style="width: 80px" class="fs-08"
                    @update:model-value="updateMax" :error-message="maxErr" :error="maxErr !== null" stack-label
                    :bottom-slots="false"
                />
            </div>
        </template>
    </div>
</template>

<script>
    import {toRefs, ref, computed, watch} from "vue";
    import axios from "axios";
    import {debounce} from "quasar";

    import {hasKey, urls} from "@screenx/core/utils.js";

    // import {propDetails} from "./utils";

    export default {
        props: {
            filter: Object,
            cfg: Object,
            detailParams: {
                type: Object,
                default(){
                    return {};
                }
            }
        },
        emits: ["eval", "update:details"],
        setup(props, {emit}){
            const {filter, cfg, detailParams} = toRefs(props);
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
                    if(
                        Number.isInteger(details.value.min)
                        && Number.isInteger(details.value.max)
                        && ((details.value.max - details.value.min) > 1)
                    ){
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
                return ret;
            });

            watch(filterVal, function(){
                emit("eval", filterVal.value);
            }, {deep: true});

            const propLoaded = ref(false);
            (async function(){
                const res = (
                    await axios.get(
                        await urls(
                            `${cfg.value.appNamespace}:prop-details`,
                            [name || filter.value.name]
                        ),
                        {
                            params: detailParams.value,
                        }
                    )
                ).data;
                emit("update:details", res);
                const mv = {...model.value};
                model.value = {min: Math.floor(res.min), max: Math.ceil(res.max), ...mv};
                value.value = {...mv};
                details.value = res;
                propLoaded.value = true;
            })()

            const detailsEmpty = computed(function(v){
                return Object.keys(details.value).length == 0;
            });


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

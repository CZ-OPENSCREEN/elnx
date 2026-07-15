<template>
    <div>
        <div class="flex">
            <q-select
                :class="{'reset': reset && initValues.length}"
                class="tag-input"
                v-bind="$attrs"
                multiple :options="options" use-input :input-debounce="0"
                @filter="filterFn" use-chips :label="$attrs.label ||'Tags'"
                @new-value="newVal" option-label="name" option-value="name"
                options-selected-class="text-accent" :model-value="modelValue"
                @update:model-value="updateModelValue"
            >
                <template #option="scope">
                    <q-item v-bind="scope.itemProps">
                        <q-item-section>
                            {{scope.opt.name}}
                        </q-item-section>
                        <q-item-section side>{{scope.opt.count}} x</q-item-section>
                    </q-item>
                </template>

                <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
                    <slot :name="slotName" v-bind="scope || {}"/>
                </template>


            </q-select>

            <template v-if="reset && initValues.length">
                <q-btn size="sm" color="primary" icon="fa fa-undo" @click="resetValues" style="width: 50px">
                    <q-tooltip>Restore original tags</q-tooltip>
                </q-btn>
            </template>
        </div>

        <div class="fs-08 bg-sx-gray text-sx-dark-black q-px-sm q-py-xs fw-400 full-width">
            <i class="fas fa-info-circle"></i>
            Confirm tags by pressing enter
        </div>
        <input v-if="name" type="hidden" :name="name" :value="formVal">
    </div>
</template>

<style scoped>
    .tag-input{
        width: 100%;
    }

    .tag-input.reset{
        width: calc(100% - 50px);
    }
</style>

<script>
import axios from "axios";
import {ref, toRefs, computed, onMounted} from "vue";
import {debounce} from "quasar";


import {urls} from "@screenx/core/utils.js";

export default {
    props: {
        autosave: {
            type: Boolean,
            default: false,
        },
        model: {
            type: String,
            required: true,
        },
        pk: {
            default: null
        },
        name: String,
        newValue: {
            type: Boolean,
            default: true,
        },
        modelValue: Array,
        autocompleteFilter: Object,
        "onUpdate:modelValue": [Function, Array],
        reset: {
            type: Boolean,
            default: false,
        },
        autocompleteUrl: String,
    },
    setup(props, {attrs}){
        const url = ref("");
        const {
            pk, model, autosave, autocompleteFilter,
            newValue, modelValue, "onUpdate:modelValue": _updateModelValue,
            autocompleteUrl,
        } = toRefs(props);

        function updateModelValue(val){
            if(Array.isArray(_updateModelValue.value)){
                for(const umv of _updateModelValue.value){
                    umv(val);
                }
            }
            else{
                _updateModelValue.value(val);
            }
        }

        // const updateModelValue = computed(()=>attrs["onUpdate:modelValue"]);

        const initValues = [];

        function resetValues(){
            updateModelValue(initValues);
        }

        onMounted(function(){
            if(modelValue.value && modelValue.value.length && modelValue.value[0].constructor === String){
                const val = modelValue.value.map(v=>{
                    return {name: v};
                })
                initValues.push(...val);
                updateModelValue(val);
            }
        });

        const options = ref([]);

        // async function getTags(){
        //     const resp = await axios.get(url.value, {
        //         params: {
        //             model: model.value,
        //             pk: pk.value,
        //         }
        //     });
        // }

        if(!autocompleteUrl.value){
            urls("tags").then(u=>{
                url.value = u;
            })
        }

        const _filterTags = debounce(async function(val, done){
            console.log(autocompleteUrl.value);
            const res = await axios.get(autocompleteUrl.value || url.value, {
                params: {
                    model: model.value,
                    term: val,
                    action: "autocomplete",
                    filter: autocompleteFilter.value ? JSON.stringify(autocompleteFilter.value) : null,
                }
            });
            options.value = res.data.tags;
            done();
        });


        async function filterFn(val, done){
            options.value = [];
            done();
            _filterTags(val, done);
        }


        async function newVal(val, done){
            val = val.replace(",", "");
            if(newValue.value){
                if(autosave.value){
                    await axios.patch(url.value, {
                        tag: val,
                        model: model.value,
                        pk: pk.value,
                    })
                }
                done({name: val}, "add-unique");
            }
            else{
                done(val);
            }
        }

        const formVal = computed(()=>{
            return modelValue.value.map(v=>v.name).join(",");
        });

        return {
            options, filterFn, newVal, updateModelValue, formVal, initValues, resetValues,
        }
    },
}
</script>

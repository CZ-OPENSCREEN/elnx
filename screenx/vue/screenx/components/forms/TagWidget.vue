<template>
    <q-select
        v-bind="$attrs"
        multiple :options="options" use-input
        @filter="filterFn" use-chips label="Tags"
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
    <input v-if="name" type="hidden" :name="name" :value="formVal">
</template>

<script>
import axios from "axios";
import {ref, toRefs, computed, onMounted} from "vue";

import {urls} from "@screenx/core/utils";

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
    },
    setup(props, {attrs}){
        const url = ref("");
        const {
            pk, model, autosave, autocompleteFilter,
            newValue, modelValue, "onUpdate:modelValue": updateModelValue,
        } = toRefs(props);

        // const updateModelValue = computed(()=>attrs["onUpdate:modelValue"]);

        onMounted(function(){
            if(modelValue.value && modelValue.value.length && modelValue.value[0].constructor === String){
                const val = modelValue.value.map(v=>{
                    return {name: v};
                })
                if(Array.isArray(updateModelValue.value)){
                    for(const umv of updateModelValue.value){
                        umv(val);
                    }
                }
                else{
                    umv(val);
                }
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

        urls("tags").then(u=>{
            url.value = u;
        })
        async function filterFn(val, done){
            const res = await axios.get(url.value, {
                params: {
                    model: model.value,
                    term: val,
                    action: "autocomplete",
                    filter: autocompleteFilter.value ? JSON.stringify(autocompleteFilter.value) : null,
                }
            });
            options.value = res.data.tags;
            done();
        }


        async function newVal(val, done){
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
                done();
            }
        }

        const formVal = computed(()=>{
            return modelValue.value.map(v=>v.name).join(",");
        });

        return {
            options, filterFn, newVal, updateModelValue, formVal
        }
    },
}
</script>
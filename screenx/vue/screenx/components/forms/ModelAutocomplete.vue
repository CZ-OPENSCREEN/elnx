<template>
    <q-select
        @filter="filterFn"
        :options="eoptions" use-input :model-value="modelValue" @update:model-value="updateModelValue"

        :placeholder="placeholder || (modelValue ?  '' : `Search ${$attrs.label}`)"
        options-selected-class="text-accent"
        v-intersection.once="visibilityChanged" :multiple="multiple"
    >
        <template #no-option v-if="typeHint">
            <q-item>
                <q-item-section>
                    Start typing...
                </q-item-section>
            </q-item>
        </template>
        <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
            <slot :name="slotName" v-bind="scope || {}"/>
        </template>
    </q-select>
</template>

<script>
    import {modelAutocomplete} from "@screenx/core/composables/autocomplete";
    import {toRefs, watch, ref, computed} from "vue";
    // import axios from "axios";

    export default {
        props: {
            model: String,
            url: String,
            optionsExtend: Array,
            required: Boolean,
            disableLocalOptions: { // to force server filtering
                type: Boolean,
                default: false,
            },
            prefilter: {
                type: Object,
                default: null,
            },
            prefilterExclude: {
                type: Object,
                default: null,
            },
            orderBy: null,
            processOptions: {
                type: Function,
                default: opts=>opts
            },
            autocompleteExtra: Object,
            keepObject: {
                type: Boolean,
                default: false,
            },
            modelValue:{},
            "onUpdate:modelValue": Function,
            multiple: {
                type: Boolean,
                default: false,
            },
            placeholder: null,
            optionsSort: {
                type: Function
            }
        },
        setup(props, {attrs}){
            const {
                model, disableLocalOptions, prefilter, prefilterExclude, orderBy, processOptions, optionsExtend, multiple,
                autocompleteExtra, keepObject, "onUpdate:modelValue": updateModelValue, modelValue, optionsSort
            } = toRefs(props);
            // const visible = ref(false);
            const {
                options, filter, optionsLocal, refreshLocalOptions, filterServer, init
            } = modelAutocomplete(
                model, disableLocalOptions.value ? false : null, prefilter, prefilterExclude, orderBy, keepObject, autocompleteExtra, /*visible,*/ optionsSort
            );

            watch([prefilter, prefilterExclude], function(){
                refreshLocalOptions();
            }, {deep: true});


            const typeHint = ref(false);
            const eoptions = computed(function(){
                const eo = typeHint.value ? [] : optionsExtend.value;
                return processOptions.value([...(eo || []), ...options.value]);
            });


            async function filterFn(val, update){
                if(!init.value){
                    await refreshLocalOptions();
                }
                if(optionsLocal.value === false && val.length < 1){
                    typeHint.value = true;
                    options.value = [];
                    update();
                    return;
                }
                typeHint.value = false;
                await filter(val);
                update();
            }

            async function mapValue(){
                const update = updateModelValue.value;
                let val = modelValue.value;
                if(update){
                    
                    // to unify, we always work with list
                    if(val === undefined || val === null){
                        val = [];
                    }
                    else if(val.constructor !== Array){
                        val = [val];
                    }

                    val = val.map(v=>{
                        if(v && v.constructor === Object){
                            return v[attrs.optionValue || 'value'];
                        }
                        return v;
                    });

                    // make value mapping
                    const valMap = {};
                    for(const v of val){
                        valMap[v] = null;
                    }

                    // first try to map from local option (mostly because of empty values from extended options)
                    for(const vk of Object.keys(valMap)){
                        for(const o of eoptions.value){
                            if(o.value == vk){
                                valMap[vk] = o;
                            }
                        }
                    }

                    // query server for the rest
                    const unmapped = Object.keys(valMap).filter((k)=>(valMap[k]===null && k != "" &&!isNaN(Number(k))));
                    if(unmapped.length){
                        if(!init.value){
                            await refreshLocalOptions();
                        }
                        // const res = (await axios.get(this.url, {
                        //     params: {
                        //         model: this.model,
                        //         pk: unmapped,
                        //     }
                        // })).data.results;
                        const res = (await filterServer(unmapped)).results;
                        for(const r of res){
                            const opt = {
                                value: r.pk,
                                label: r._label,
                            };
                            if(keepObject.value){
                                opt.object = r
                            }
                            valMap[r.pk] = opt;
                        }
                    }
                    const mapped = [];
                    for(const v of val){
                        const mval = valMap[v];
                        if(mval){
                            mapped.push(mval);
                        }
                    }
                    if(multiple.value){
                        update(mapped);
                    }
                    else{
                        if(mapped.length){
                            update(mapped[0]);
                        }
                        else{
                            update(null);
                        }
                    }
                }
            }

            watch(modelValue, function(val){
                if(val && val.constructor !== (multiple.value ? Array : Object)){
                    mapValue();
                }
            });

            function visibilityChanged(entry){
                if(entry.isIntersecting){
                    // visible.value = true;
                    mapValue();
                }
            }

            return {
                options, filter, optionsLocal, refreshLocalOptions, filterServer, visibilityChanged,
                eoptions, filterFn, updateModelValue, typeHint, mapValue
            }
        },
    }
</script>
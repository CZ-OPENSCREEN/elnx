<template>
    <q-select
        @filter="filterFn"
        :options="eoptions"
        use-input
        :placeholder="$attrs.modelValue ?  '' : `Search ${$attrs.label}`"
        options-selected-class="text-accent"
    >
        <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
            <slot :name="slotName" v-bind="scope || {}"/>
        </template>
    </q-select>
</template>

<script>
    import {modelAutocomplete} from "/src/screenx/composables/autocomplete";
    import {toRefs, watch, ref} from "vue";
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
            orderBy: null,
            processOptions: {
                type: Function,
                default: opts=>opts
            },
            autocompleteExtra: Object,
            keepObject: {
                type: Boolean,
                default: false,
            }
        },
        setup(props){
            const {model, url, disableLocalOptions, prefilter, orderBy, processOptions, autocompleteExtra, keepObject} = toRefs(props);
            const {
                options, filter, optionsLocal, refreshLocalOptions, filterServer
            } = modelAutocomplete(
                model, url, disableLocalOptions.value ? false : null, prefilter, orderBy, keepObject, autocompleteExtra
            );

            watch(prefilter, function(){
                console.log(prefilter.value);
                refreshLocalOptions();
            }, {deep: true});

            return {
                options, filter, optionsLocal, refreshLocalOptions, filterServer
            }
        },
        computed: {
            eoptions(){
                return this.processOptions([...(this.optionsExtend || []), ...this.options]);
            }
        },
        methods: {
            async filterFn(val, update, abort){
                if(this.optionsLocal === false && val.length < 1){
                    abort();
                    return;
                }
                await this.filter(val);
                update();
            }
        },
        async mounted(){
            // if we got values set, map it to options
            // handle both single a multi select
            let val = this.$attrs.modelValue;
            const update = this.$attrs["onUpdate:modelValue"];
            if(update){
                const multiple = this.$attrs.multiple || false;
                
                // to unify, we always work with list
                if(val === undefined || val === null){
                    val = [];
                }
                else if(val.constructor !== Array){
                    val = [val];
                }

                val = val.map(v=>{
                    if(v && v.constructor === Object){
                        return v[this.$attrs.optionValue || 'value'];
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
                    for(const o of this.eoptions){
                        if(o.value == vk){
                            valMap[vk] = o;
                        }
                    }
                }

                // query server for the rest
                const unmapped = Object.keys(valMap).filter((k)=>(valMap[k]===null && k != "" &&!isNaN(Number(k))));
                if(unmapped.length){
                    // const res = (await axios.get(this.url, {
                    //     params: {
                    //         model: this.model,
                    //         pk: unmapped,
                    //     }
                    // })).data.results;
                    const res = (await this.filterServer(unmapped)).results;
                    for(const r of res){
                        const opt = {
                            value: r.pk,
                            label: r._label,
                        };
                        if(this.keepObject){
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
                if(multiple){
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
    }
</script>
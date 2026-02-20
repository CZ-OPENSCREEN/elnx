<template>
    <q-input
        type="textarea"
        v-model="value"
        @blur="emit()"
        @update:modelValue="changed=true"
        rows="1"
        :placeholder="placeholder || `Enter list of ${filter.name}s`"
    >
        <template #append>
            <q-btn @click="emit()" flat label="Set"></q-btn>
        </template>
    </q-input>
</template>

<script>
    import {idFilterSortMap} from "@screenx/core/components/browse/utils.js";
    // import { EnhancedSet as ESet } from '@datastructures-js/set';

    export default {
        props: {
            filter: Object,
            process: {
                type: Boolean,
                default: true,
            },
            placeholder: String
        },
        emits: ["eval", "updateFilter"],
        data(){
            let val;
            if(this.process){
                val = this.filter.value && this.filter.value.values ? this.filter.value.values || "" : "";
                const valC = val.constructor;
                if(valC === Array || valC === Set){
                    val = [...val].join(",");
                }
            }
            else{
                val = this.filter.value?.value || "";
            }
            return {
                value: val,
                changed: false,
            }
        },
        methods: {
            emit(){
                if(this.changed){
                    this.changed = false;
                    let data;
                    if(this.process){
                        const vals = new Set();
                        for(const val of this.value.split(/ +|\n|,/)){
                            if(val){
                                vals.add(val);
                            }
                        }
                        if (vals.size == 0) {
                            data = undefined
                        } else {
                            data = {
                                values: [...vals],
                            }
                        }
                    }
                    else{
                        data = {value: this.value};
                    }
                    this.$emit(
                        "eval",
                        // {
                        //     values: [...vals],
                        // },
                        data,
                        (f)=>{
                            if(f.data && f.data.missing){
                                this.$q.notify({
                                    message: `Some ${this.filter.label}(s) were not found: ${f.data.missing.join(", ")}`,
                                    type: "warning",
                                });
                            }
                            if(this.filter.sortable !== false){
                                this.$emit("updateFilter", {
                                    sortable: true,
                                    sortMap: idFilterSortMap(f),
                                })
                            }
                        }
                    );
                }
            }
        }
    }
</script>

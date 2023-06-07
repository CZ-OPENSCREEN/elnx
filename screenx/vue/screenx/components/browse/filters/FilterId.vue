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
    import {idFilterSortMap} from "/src/screenx/components/browse/utils";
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
                        data = {
                            values: [...vals],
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
                            if(f.data && f.data.ids){
                                const ids = new Set(f.data.ids);
                                const qset = new Set(this.value.split(/ +|\n|,/));
                                if(ids.size != qset.size){
                                    this.$q.notify({
                                        message: `It appears that some (${qset.size - ids.size}) records were not found`,
                                        type: "warning",
                                    });
                                }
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
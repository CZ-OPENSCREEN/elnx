<template>
    <div class="row">
        <q-select
            :options="options"
            v-model="mode"
            class="col-4"
            label="Mode"
            @update:modelValue="changed=true;emit();"
            dense
        ></q-select>
        <q-input
            type="number"
            v-model.number="value"
            :label="mode.value == 'range' ? 'From' : 'Value'"
            :class="mode.value == 'range' ? 'col-4' : 'col-8'"
            @keydown.enter="emit()"
            @blur="emit()"
            @update:modelValue="changed=true"
            dense
        ></q-input>
        <q-input
            v-if="mode.value=='range'"
            class='col-4'
            label="To"
            type="number"
            v-model.number="value2"
            @keydown.enter="emit()"
            @blur="emit()"
            @update:modelValue="changed=true"
            dense
        ></q-input>
        <q-select
            :options="statOptions"
            v-model="stat"
            class="col-4"
            label="Stat"
            @update:modelValue="changed=true;emit();"
            dense
        ></q-select>
    </div>
</template>

<script>

    import {toRefs, ref} from "vue";
    import {numericModeOptions} from "../composables/filters.js";

    export default {
        props: ["filter"],
        setup(props){
            const {filter} = toRefs(props);
            const val = filter.value.value;
            const {options, mode} = numericModeOptions(val && val.mode ? val.mode : undefined);
            const statOptions = ["at_least_one", "mean", "min", "max"]
            const stat = ref(val && val.stat ? val.stat : statOptions[0]);
            return{
                statOptions,
                options,
                mode,
                stat
            }
        },
        data(){
            let value = "", value2 = "";
            if(this.filter.value){
                const v = this.filter.value;
                value = v.value || "";
                value2 = v.value2 || "";
            }
            return {
                value,
                value2,
                changed: false,
            }
        },
        methods: {
            getValue(){
                // const val = this.value.trim() == "" ? NaN : Number(this.value);
                const val = this.value;
                if(val === ""){
                    return null;
                }
                const ret = {
                    value: val,
                    mode: this.mode.value,
                    stat: this.stat,
                }
                if(ret.mode == "range"){
                    // const val2 = Number(this.value2);
                    const val2 = this.value2;
                    // if(!this.value2.trim() || isNaN(val2)){
                    //     return null;
                    // }
                    if(val2 == ""){
                        return null;
                    }
                    ret.value2 = val2;
                }
                return ret;
            },
            emit(){
                if(!this.changed){
                    return;
                }
                this.$emit("eval", this.getValue());
                this.changed = false;
            }
        }
    }
</script>
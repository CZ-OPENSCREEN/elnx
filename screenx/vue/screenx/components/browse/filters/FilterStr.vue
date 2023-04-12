<template>
    <div>
        <div :class="{row: !noMode}">
            <div class="col-4" v-if="!noMode">
                <q-select
                    :options="options"
                    :model-value="mode"
                    label="Mode"
                    @update:model-value="selectInput"
                    dense
                ></q-select>
            </div>
            <div :class="{'col-8': !noMode}">
                <q-input
                    v-model="value"
                    label="Value"
                    @keydown.enter="this.emit()"
                    @blur="emit()"
                    @update:modelValue="changed=true"
                    dense
                    autofocus
                ></q-input>
            </div>
        </div>
    </div>
</template>

<script>
    export default {
        props: {
            filter: Object,
            noMode: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["eval"],
        data(){
            const options = [
                {
                    value: "startswith",
                    label: "Starts with",
                },
                {
                    value: "contains",
                    label: "Contains",
                },
                {
                    value: "endswith",
                    label: "Ends with",
                },
                {
                    value: "exact",
                    label: "Exact",
                }
            ];
            let mode = options[1];
            let value = "";
            if(this.filter.value){
                const val = this.filter.value;
                value = val.value || "";
                if(val.mode){
                    for(const opt of options){
                        if(opt.value == val.mode){
                            mode = opt;
                            break;
                        }
                    }
                }
            }
            return {
                options,
                mode,
                value,
                changed: false,
            }
        },
        methods: {
            getValue(){
                if(this.value.trim()){
                    const ret = {
                        value: this.value,
                    }
                    if(!this.noMode){
                        ret.mode = this.mode.value;
                    }
                    return ret;
                }
                else{
                    return null;
                }
            },
            selectInput(val){
                this.mode = val;
                if(this.value){
                    this.emit();
                    this.changed = true;
                }
            },
            emit(){
                if(this.changed){
                    this.$emit("eval", this.getValue());
                    this.changed = false;
                }
            }
        }
    }
</script>
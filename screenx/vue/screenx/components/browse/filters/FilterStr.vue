<template>
    <div>
        <div class="row">
            <div class="col-4">
                <q-select
                    :options="options"
                    v-model="mode"
                    label="Mode"
                    @update:modelValue="selectInput"
                    dense
                ></q-select>
            </div>
            <div class="col-8">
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
        props: ["filter"],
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
                    return {
                        value: this.value,
                        mode: this.mode.value,
                    }
                }
                else{
                    return null;
                }
            },
            selectInput(){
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
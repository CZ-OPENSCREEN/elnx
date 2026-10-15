<template>
    <q-input
        :modelValue="inputValue" @update:modelValue="update" @keydown.up.prevent="step($event)"
        @keydown.down.prevent="step($event, false)" class="conc-input" @change="emitChange" :disable="disable"
        :readonly="readonly"
    >
        <template #append>
            <div>
                <span class="spinner-btns">
                    <div class="flex column">
                        <q-btn
                            class="spinner-btn" text-color="black" color="grey-3"
                            dense unelevated size=".26em" icon="sym_o_arrow_drop_up"
                            @click="step($event)" tabindex="-1"
                        />
                        <q-btn
                            class="spinner-btn" text-color="black" color="grey-3"
                            dense unelevated size=".26em" icon="sym_o_arrow_drop_down"
                            @click="step($event, false)" tabindex="-1"
                        />
                    </div>
                </span>
            </div>
            <slot name="append"></slot>
        </template>
        <template :key="slotName" v-for="slotName in slots" v-slot:[slotName]="props">
            <slot :name="slotName" v-bind="props || {}"></slot>
        </template>
    </q-input>
</template>

<style scoped>
    .spinner-btn{
        border-radius: 0;
    }
</style>

<style>
    .spinner-btns{
        display: none;
    }

    .conc-input.q-field--focused .spinner-btns, .conc-input:hover .spinner-btns{
        display: block;
    }
</style>

<script>
    const expRe = /^(-?\d+)?(?:\.(\d+))?e((?:-|\+)?\d+)$/i;

    export default  {
        props: {
            modelValue: {},
            useExp: {
                type: Function,
                default(val){
                    return val >= 1e4 || val < 1e-2;
                }
            },
            disable: {
                type: Boolean,
                default: false,
            },
            readonly: {
                type: Boolean,
                default: false,
            },
        },
        emits: ["update:modelValue", "change"],
        data(){
            let inputValue = this.modelValue;
            if(inputValue){
                const numValue = Number(inputValue);
                if(!isNaN(numValue)){
                    if(this.useExp(numValue)){
                        inputValue = numValue.toExponential();
                    }
                }
            }
            return {
                changed: false,
                inputValue,
            }
        },
        setup(props, {emit}){
            function emitChange(val){
                emit("change", val);
            }

            return {
                // emitChange: debounce(emitChange),
                emitChange,
            }
        },
        methods: {
            update(val){
                this.inputValue = val;
                val = parseFloat(val);
                if(!isNaN(val)){
                    this.changed = true;
                    this.$emit("update:modelValue", val);
                }
                else{
                    this.$emit("update:modelValue", null);
                }
            },
            step(event, increase=true){
                if(this.disable || this.readonly){
                    return;
                }
                const ctrl = event.ctrlKey;
                let val = Number(this.inputValue);
                let numRes
                if(val < 0){
                    this.inputValue = 0;
                    this.changed = true;
                    this.$emit("update:modelValue", val);
                    return;
                }
                else if(val == 0){
                    val = numRes = increase ? 1 : 0.1;
                }
                else{
                    // const vom = orderOfMagnitude(val);
                    const vexp = val.toExponential();
                    const vparsed = vexp.match(expRe);
                    if(!vparsed){
                        return;
                    }
                    let [,i,f,e] = vparsed;
                    i = i ? parseInt(i) : 0;
                    if(ctrl){
                        increase ? e++ : e--;
                    }
                    else{
                        increase ? i++ : i--;
                        if(i > 9){
                            i -= 9;
                            e++;
                        }
                        else if(i < 1){
                            i += 9
                            e--;
                        }
                    }
                    const expRes = `${i}${f ? `.${f}` : ''}e${e}`;
                    numRes = Number(expRes);
                    if(numRes >= 1e4 || numRes < 1e-2){
                        val = expRes;
                    }
                    else{
                        val = numRes;
                    }
                }
                this.inputValue = val;
                this.changed = true;
                this.$emit("update:modelValue", numRes);
                this.emitChange(numRes);
            },
        },
        computed: {
            slots(){
                const res = [];
                for(const slot of Object.keys(this.$slots)){
                    if(slot != "append"){
                        res.push(slot);
                    }
                }
                return res;
            }
        },
        watch: {
            modelValue(val){
                if(!this.changed){
                    const numVal = Number(val);
                    if(!isNaN(numVal) && this.useExp(numVal)){
                        val = numVal.toExponential();
                    }
                    this.inputValue = val;
                }
                else{
                    this.changed = false;
                }
            }
        }
    }
</script>
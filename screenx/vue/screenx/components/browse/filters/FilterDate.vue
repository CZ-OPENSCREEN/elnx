<template>
    <div class="row">
        <q-select
            class="col-4"
            :options="options"
            v-model="mode"
            label="Mode"
            @update:modelValue="changed=true;emit();"
            dense
        ></q-select>
            <!-- :rules="['date']" -->
        <q-input
            v-model="date"
            v-if="mode.value != 'null'"
            mask="date"
            :class="mode.value == 'range' ? 'col-4' : 'col-8'"
            :label="mode.value == 'range' ? 'From' :  'Date'"
            ref="d1"
            hide-bottom-space
            @update:modelValue="changed=true"
            @click="dateInput1=true"
            dense
            readonly
        >
            <template #append>
                <div class="cursor-pointer">
                    <q-icon name="fa fa-calendar-alt"></q-icon>
                    <q-popup-proxy v-model="dateInput1" @hide="emit()">
                        <q-date v-model="date">
                            <div class="row items-center justify-end">
                                <q-btn v-close-popup label="Close" color="primary" flat />
                            </div>
                        </q-date>
                    </q-popup-proxy>
                </div>
            </template>
        </q-input>
        <q-input
            v-model="date2"
            mask="date"
            :rules="['date']"
            class="col-4"
            label="To"
            v-if="mode.value == 'range'"
            ref="d2"
            hide-bottom-space
            @update:modelValue="changed=true"
            @click="dateInput2=true"
            dense
            readonly
        >
            <template #append>
                <div class="cursor-pointer">
                    <q-icon name="fa fa-calendar-alt"></q-icon>
                    <q-popup-proxy v-model="dateInput1" @hide="emit()">
                        <q-date v-model="date2">
                            <div class="row items-center justify-end">
                                <q-btn v-close-popup label="Close" color="primary" flat />
                            </div>
                        </q-date>
                    </q-popup-proxy>
                </div>
            </template>
        </q-input>
    </div>
</template>

<script>
    import {toRefs} from "vue";
    import {numericModeOptions} from "../composables/filters";
    // const date = new Date();
    // const strDate = `${
    //     date.getFullYear()
    // }/${
    //     String(date.getMonth() + 1).padStart(2, "0")
    // }/${
    //     String(date.getDate()).padStart(2, "0")
    // }`;
    
    export default {
        emits: ["eval"],
        props: ["filter"],
        setup(props){
            const {filter} = toRefs(props);
            const val = filter.value.value;
            const md = val ? val.mode || "gt" : "gt"; 
            const {options, mode} = numericModeOptions(md == 'null' ? undefined : md);
            if(filter.value.null){
                const n = {
                    value: "null",
                    label: "NULL",
                };
                options.value.push(n);
                if(md == 'null'){
                    mode.value = n;
                }
            }
            return {
                options,
                mode,
            }
        },
        data(){
            // let date = strDate, date2 = strDate;
            let date = null, date2 = null;
            const val = this.filter.value;
            if(val){
                date = val.date;
                date2 = val.date2;
            }
            let changed = Boolean(date);

            return {
               date,
               date2,
               dateInput1: false,
               dateInput2: false,
               changed,
            }
        },
        methods: {
            emit(){
                if(!this.changed){
                    return;
                }
                this.$nextTick(()=>{
                    let emit = true;
                    if(this.mode.value == 'null'){
                        this.$emit("eval", {mode: 'null'});
                        this.changed = false;
                        return;
                    }
                    emit = this.$refs.d1.validate();
                    if(this.mode.value == 'range'){
                        const d2 = this.$refs.d2;
                        emit = emit && d2.validate();
                    }
                    if(emit){
                        const value = {
                            date: this.date,
                            mode: this.mode.value,
                        }
                        if(value.mode == "range"){
                            value.date2 = this.date2;
                        }
                        this.$emit("eval", value);
                        this.changed = false;
                    }
                })
            }
        },
        watch: {
            date(){
                this.changed = true;
            },
            date2(){
                this.changed = true;
            },
        },
        mounted(){
            this.emit();
        }
    }
</script>
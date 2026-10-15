<template>
    <q-input
        :modelValue="modelValue" @update:modelValue="$emit('update:modelValue', $event)" v-bind="$attrs"
        :disable="disable" :readonly="readonly" :rules="[val=>inputValue !== null || 'Invalid input' ]"
    >
        <template #prepend>
            <input type="hidden" :disabled="disable" :name="name" v-if="name" :value="inputValue" />
        </template>

        <template #append v-if="!disable && !readonly">
            <q-btn round flat dense icon="sym_o_calendar_month" class="cursor-pointer">
                <q-tooltip>Set date</q-tooltip>
                <q-popup-proxy cover>
                    <q-date
                        :modelValue="modelValue" @update:modelValue="$emit('update:modelValue', $event)"
                        :mask="mask" v-bind="dateProps || {}" :first-day-of-week="1"
                    >
                        <div class="row items-center justify-end">
                            <q-btn v-close-popup label="Close" color="primary" flat />
                        </div>
                    </q-date>
                </q-popup-proxy>
            </q-btn>

            <q-btn round flat dense icon="sym_o_schedule" class="cursor-pointer" v-if="time">
                <q-tooltip>Set time</q-tooltip>
                <q-popup-proxy cover>
                    <q-time :modelValue="modelValue" @update:modelValue="$emit('update:modelValue', $event)" :mask="mask" format24h>
                        <div class="row items-center justify-end">
                            <q-btn v-close-popup label="Close" color="primary" flat />
                        </div>
                    </q-time>
                </q-popup-proxy>
            </q-btn>
        </template>

        <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
            <slot :name="slotName" v-bind="scope || {}"/>
        </template>
    </q-input>
</template>

<script>
    import {date} from "quasar";

    export default {
        props: {
            modelValue: String,
            dateProps: Object,
            disable: Boolean,
            readonly: Boolean,
            name: String,
            time: {
                type: Boolean,
                default: true,
            }
        },
        emits: ["update:modelValue"],
        data(){
            return {
                cacheDate: null,
                dtm: "YYYY-MM-DD HH:mm",
                dm: "YYYY-MM-DD",
            }
        },
        computed: {
            mask(){
                return this.time ? this.dtm : this.dm;
            },
            inputValue(){
                if(!this.modelValue){
                    return "";
                }
                if(this.hasTime){
                    try{
                        return new Date(this.modelValue).toISOString();
                    }
                    catch (e) {
                        return null;
                    }
                }
                else{
                    return this.modelValue;
                }
            },
            hasTime(){
                return date.extractDate(this.modelValue, this.dtm).getTime() > 0;
            }
        },
        methods: {
            switchTime(){
                if(this.time && !this.hasTime){
                    let hours = 12, minutes = 0;
                    if(this.cacheDate){
                        hours = this.cacheDate.getHours();
                        minutes = this.cacheDate.getMinutes();
                    }
                    const dval = new Date(this.modelValue);
                    const adval = date.adjustDate(dval, {hours, minutes});
                    this.$emit("update:modelValue", date.formatDate(adval, this.dtm));
                    this.cacheDate = null;
                }
                else if(!this.time && this.hasTime){
                    this.cacheDate = new Date(this.modelValue);
                    this.$emit("update:modelValue", date.formatDate(this.cacheDate, this.dm));
                }
            }
        },
        watch:{
            time(){
                this.switchTime();
            },
        },
        created(){
            this.switchTime()
        }
    }
</script>
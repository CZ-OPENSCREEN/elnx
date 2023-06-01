<template>
    <q-input
        :modelValue="modelValue" @update:modelValue="$emit('update:modelValue', $event)" v-bind="$attrs"
        :disable="disable" :readonly="readonly" :rules="[val=>inputValue !== null || 'Invalid input' ]"
    >
        <template #prepend>
            <input type="hidden" :name="name" v-if="name" :value="inputValue" />
        </template>

        <template #append v-if="!disable && !readonly">
            <q-btn round flat dense icon="fa fa-calendar" class="cursor-pointer">
                <q-tooltip>Set date</q-tooltip>
                <q-popup-proxy cover>
                    <q-date :modelValue="modelValue" @update:modelValue="$emit('update:modelValue', $event)" :mask="mask" v-bind="dateProps || {}">
                        <div class="row items-center justify-end">
                            <q-btn v-close-popup label="Close" color="primary" flat />
                        </div>
                    </q-date>
                </q-popup-proxy>
            </q-btn>

            <q-btn round flat dense icon="fa fa-clock" class="cursor-pointer">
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
    export default {
        props: ["modelValue", "dateProps", "disable", "readonly", "name"],
        emits: ["update:modelValue"],
        data(){
            return {
                mask: "YYYY-MM-DD HH:mm",
            }
        },
        computed: {
            inputValue(){
                if(!this.modelValue){
                    return "";
                }
                try{
                    return new Date(this.modelValue).toISOString();
                }
                catch (e) {
                    return null;
                }
            }
        }
    }
</script>
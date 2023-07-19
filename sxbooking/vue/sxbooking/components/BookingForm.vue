<template>
    <q-card class="booking-dialog">
        <dialog-header>{{booking === null ? 'Create' : 'Modify'}} booking</dialog-header>
        <q-card-section>
            <q-form ref="bookingFormEl" @submit.prevent="confirmBooking">
                <input v-bind="fields.clash_approve">
                <div class="flex items-center">
                    <model-autocomplete :readonly="readonly || !permissions.change_user" v-bind="fields.user"></model-autocomplete>
                </div>
                <slot name="bookingObject" v-bind="slotAttrs">
                    
                </slot>
                <!-- <q-select
                    v-model="bookingDevice" option-value="id" use-chips multiple options-selected-class="text-accent"
                    label="Devices" use-input @filter="deviceFilter" :options="deviceOptions" :readonly="Boolean(data.id)"
                    :error="deviceError !== null" :error-message="deviceError"
                ></q-select>
                <input type="hidden" v-bind="fields.device"> -->
                <q-select :readonly="readonly" v-bind="fields.type" v-show="fields.type.options.length > 1"></q-select>
                <date-time-input :readonly="readonly" v-bind="fields.booked_from"></date-time-input>
                <date-time-input :readonly="readonly" :date-props="{options: dateLimit}" v-if="useEndDate" v-bind="fields.booked_to">
                    <template #after v-if="!readonly">
                        <q-btn flat dense icon="fa fa-sync" @click="duration=!duration">
                            <q-tooltip>Switch duration / end date</q-tooltip>
                        </q-btn>
                    </template>
                </date-time-input>

                <div class="row">
                    <q-input
                        v-if="!useEndDate" :readonly="readonly"
                        v-bind="fields.duration" step="0.5" class="col-6"
                    >
                        <template #before v-if="!readonly">
                            <q-btn flat dense icon="fa fa-sync" @click="duration=!duration">
                                <q-tooltip>Switch duration / end date</q-tooltip>
                            </q-btn>
                        </template>
                    </q-input>
                    <q-input :readonly="readonly" :class="{'col-6': !useEndDate, 'col': useEndDate}" v-bind="fields.label"></q-input>
                </div>

                <slot name="afterTime" v-bind="slotAttrs">
                    
                </slot>

                <!-- <template v-if="['booking', 'request'].indexOf(data.type) >= 0">
                    <model-autocomplete
                        :readonly="readonly" v-bind="fields.project"
                        :autocomplete-extra="{
                            serializer_params: JSON.stringify({include: ['roles']}),
                            serializer: 'sxassay.api.serializers.ProjectSerializer'
                        }"
                        :processOptions="projectSort" keep-object
                    ></model-autocomplete>
                    <model-autocomplete
                        :disable="!data.project?.value" v-bind="fields.experiment"
                        :prefilter="experimentPrefilter" :readonly="readonly"
                    ></model-autocomplete>
                </template> -->
                <div v-if="data.type != 'failure'">
                    <q-toggle label="Repeat" v-bind="fields.repeat" :disable="readonly"></q-toggle>
                    <div v-if="data.repeat">
                        <q-select :readonly="readonly" v-bind="{...fields.period, options: periodOptions}"></q-select>
                        <div class="flex">
                            <div class="q-mt-md"><b>End</b></div>
                            <q-toggle :disable="readonly" v-bind="fields.endless"></q-toggle>
                            <q-input :readonly="readonly" :disable="fields.endless.modelValue" type="number" v-bind="fields.repetitions" class="q-ml-md col-grow">
                                <template #after v-if="data.clashes && data.clashes.length">
                                    <q-btn flat icon="fa fa-list-alt">
                                        <q-popup-proxy>
                                            <q-card>
                                                <q-card-section>
                                                    <q-list dense>
                                                        <q-item v-for="[d, date] in data.clashes">
                                                            <q-item-section>{{d}} on {{new Date(date).toLocaleString()}}</q-item-section>
                                                        </q-item>
                                                    </q-list>
                                                </q-card-section>
                                            </q-card>
                                        </q-popup-proxy>
                                        <q-tooltip>Show details</q-tooltip>
                                    </q-btn>
                                </template>
                            </q-input>
                        </div>
                    </div>
                </div>
                <slot name="afterRepeat" v-bind="slotAttrs">
                    
                </slot>
                <!-- <div>
                    <q-toggle v-bind="fields.room_restriction"></q-toggle>
                    <q-input v-if="data.room_restriction" v-bind="fields.restriction_label"></q-input>
                </div> -->
                <div class="flex justify-between q-mt-lg">
                    <div v-if="data.type == 'request' && permissions.approve && data.id">
                        <q-btn color="positive" icon="fa fa-check" round class="q-mr-md" @click="approve(true)">
                            <q-tooltip>Approve</q-tooltip>
                        </q-btn>
                        <q-btn color="negative" icon="fa fa-times" round @click="approve(false)">
                            <q-tooltip>Reject</q-tooltip>
                        </q-btn>
                    </div>
                    <div v-else></div>
                    <div v-if="!readonly">
                        <q-btn label="Delete booking" color="secondary" @click="deleteEvent(data.id)" v-if="data.id" class="q-mr-md" />
                        <q-btn
                            type="submit" :label="`${data.id ? 'Modify' : 'Create'} ${data.type}`"
                            :color="eventColor({event: {type: data.type}})" :loading="submitLoading"
                        />
                    </div>
                    <div v-else></div>
                </div>
            </q-form>
        </q-card-section>
    </q-card>
</template>

<script>
    import {toRefs, ref, watch, computed} from "vue";

    import DialogHeader from "/src/screenx/components/DialogHeader";
    import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    import DateTimeInput from "/src/screenx/components/forms/DateTimeInput";

    import formHandle from "./composables_form";
    import {eventColor} from "./composables_booking";

    export default {
        props: ["form", "date", "permissions", "booking", "data"],
        components: {DialogHeader, ModelAutocomplete, DateTimeInput},
        setup(props, {emit}){
            const {form: bookingForm, date, data: initData, booking, permissions} = toRefs(props);
            const duration = ref(true);
            const useEndDate = computed(function(){
                return !duration.value;
            });
            // const readonly = ref(false);
            const readonly = computed(function(){
                let res = false;
                if(booking.value){
                     if(!permissions.value.administrate){
                        const approve = booking.value.type == 'request' && permissions.value.approve;
                        if(booking.value.type != 'booking' && !approve){
                            res = true;
                        }
                        if(booking.value.userid != permissions.value.user_id && !permissions.value.modify_others){
                            if(approve){
                                res = true;
                            }
                        }
                    }
                }
                return res;
            });

            const {
                data, errors, fieldsCfg, confirmRepating, confirmBooking,
                periodOptions, submitLoading, fields, dateLimit
            } = formHandle(bookingForm, date, initData, booking, readonly);
            const bookingFormEl = ref(null);

            // const fields = fieldsCfg();
            const slotAttrs = ref({
                data, errors, fields, readonly
            });
            return {
                data, errors, fields, bookingFormEl, eventColor, slotAttrs, submitLoading, readonly,
                confirmRepating, confirmBooking, periodOptions, duration, useEndDate, dateLimit
            };

        }
    }
</script>
<template>
    <q-card class="booking-dialog">
        <dialog-header>
            <template v-if="booking && booking.external">
                <a :href="booking.bookingLink" class="href">External booking</a>
            </template>
            <template v-else>
                {{booking === null ? 'Create' : readonly ? 'View' : 'Modify'}} booking
            </template>
            <template #right>
                <q-btn v-if="!ireadonly && readonly" flat icon="sym_o_edit_square" @click="manualEdit=true">
                    <q-tooltip>Edit</q-tooltip>
                </q-btn>
            </template>
        </dialog-header>
        <q-card-section>
            <q-form ref="bookingFormEl" @submit.prevent="confirmBooking" novalidate>
                <input v-bind="fields.clash_approve">
                <div class="flex items-center">
                    <model-autocomplete :readonly="readonly || !permissions.change_user" v-bind="fields.user"></model-autocomplete>
                </div>
                <slot name="bookingObject" v-bind="slotAttrs">
                    
                </slot>
                <slot name="type" v-bind="slotAttrs">
                    <div class="flex">
                        <q-select :readonly="readonly" v-bind="fields.type" v-show="fields.type.options.length > 1" class="col-grow" ></q-select>
                        <q-toggle v-bind="fields.whole_day" v-if="timeToggle===null" :disable="readonly"></q-toggle>
                        <input v-else type="hidden" :name="fields.whole_day.name" :value="fields.whole_day.modelValue">
                    </div>
                </slot>
                <slot name="afterType" v-bind="slotAttrs">
                    
                </slot>
                <date-time-input
                    :readonly="readonly" v-bind="fields.booked_from"
                    @update:model-value="BFChanged" :time="!formData.whole_day"
                    :name="`${formData.whole_day ? 'd' : ''}booked_from`"
                />
                <date-time-input
                    @update:model-value="updateEndTime" :readonly="readonly" :date-props="{options: dateLimit}"
                    v-if="useEndDate" v-bind="fields.booked_to" :time="!formData.whole_day"
                    :name="`${formData.whole_day ? 'd' : ''}booked_to`"
                >
                    <template #after v-if="!readonly">
                        <q-btn flat dense icon="sym_o_sync" @click="duration=!duration" v-if="!formData.whole_day">
                            <q-tooltip>Switch duration / end date</q-tooltip>
                        </q-btn>
                    </template>
                </date-time-input>

                <div class="d-grid grid-md-col-2">
                    <q-input
                        v-if="!useEndDate" :readonly="readonly" @update:model-value="syncEndTime"
                        v-bind="fields.duration" step="any" class="col-6"
                    >
                        <template #before v-if="!readonly">
                            <q-btn flat dense icon="sym_o_sync" @click="duration=!duration">
                                <q-tooltip>Switch duration / end date</q-tooltip>
                            </q-btn>
                        </template>
                    </q-input>
                    <q-input :readonly="readonly" :class="{'col-6': !useEndDate, 'col': useEndDate}" v-bind="fields.label"></q-input>
                </div>

                <slot name="afterTime" v-bind="slotAttrs">
                    
                </slot>
                <div class="q-my-sm text-warning text-caption" style="color: var(--q-warning)"
                     v-if="['NC', 'DOC', 'SL', 'SD'].includes(bookingType?.name)">
                    Do not fill out any health related details into ScreenX.
                    <div v-if="bookingType?.name == 'DOC'">
                        Use note for info like "there tend to be queues, I might arrive later".
                    </div>
                    <div v-else>
                        Use note for info like "in urgent matters, contact me via phone call".
                    </div>
                </div>
                <div v-if="formData.type != 'failure' && !noRepeat">
                    <q-toggle label="Repeat" v-bind="fields.repeat" :disable="readonly"></q-toggle>
                    <div v-if="formData.repeat">
                        <q-select :readonly="readonly" v-bind="{...fields.period, options: periodOptions}"></q-select>
                        <div class="flex">
                            <div class="q-mt-md"><b>End</b></div>
                            <q-toggle :disable="readonly" v-bind="fields.endless"></q-toggle>
                            <q-input :readonly="readonly" :disable="fields.endless.modelValue" type="number" v-bind="fields.repetitions" class="q-ml-md col-grow">
                                <template #after v-if="formData.clashes && formData.clashes.length">
                                    <q-btn flat icon="sym_o_list_alt">
                                        <q-popup-proxy>
                                            <q-card>
                                                <q-card-section>
                                                    <q-list dense>
                                                        <q-item v-for="[d, date] in formData.clashes" :key="`${d}-${date}`">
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
                <div v-if="booking && booking.rejected">
                    <b class="text-negative">REJECTED</b>
                    <template v-if="booking.rejected_by"> ({{booking.rejected_by}})</template>
                    <template v-if="booking.rejected_reason">: {{booking.rejected_reason}}</template>
                </div>
                <div class="q-mt-lg" v-else>
                    <div v-if="approveButtons">
                        <q-btn color="positive" icon="sym_o_check" round class="q-mr-md" @click="approve(true)">
                            <q-tooltip>Approve</q-tooltip>
                        </q-btn>
                        <q-btn color="negative" icon="sym_o_close" round @click="approve(false)">
                            <q-tooltip>Reject</q-tooltip>
                        </q-btn>
                    </div>
                    <!-- <div v-else></div> -->
                    <div v-if="!readonly" class="flex justify-between no-wrap items-center">
                        <div v-if="booking" class="q-gutter-sm">
                            <q-btn
                                :label="rmNoLabel ? null : 'Delete booking'" color="secondary"
                                @click="deleteEvent(booking.id)" icon="sym_o_delete" v-if="permissions.administrate"
                            >
                                <q-tooltip>Delete booking</q-tooltip>
                            </q-btn>
                            <q-btn v-if="!approveButtons" :label="rmNoLabel ? null : 'Cancel booking'" color="secondary" @click="cancelEvent(booking.id)" icon="sym_o_close">
                                <q-tooltip v-if="rmNoLabel">Cancel booking</q-tooltip>
                            </q-btn>
                        </div>
                        <q-btn
                            type="submit" :label="`${booking ? 'Modify' : 'Create'} ${bookingType.label}`"
                            :color="bookingType.color" :loading="submitLoading" icon="sym_o_check"
                        />
                        <slot name="actions" v-bind="slotAttrs" :cancelEvent="cancelEvent" :deleteEvent="deleteEvent"></slot>
                    </div>
                    <div v-else>
                        <slot name="actions" v-bind="slotAttrs" :cancelEvent="cancelEvent" :deleteEvent="deleteEvent"></slot>
                    </div>
                </div>
            </q-form>
        </q-card-section>
    </q-card>
</template>

<script>
    import {toRefs, ref, computed, nextTick, onMounted} from "vue";

    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";
    import DateTimeInput from "@screenx/core/components/forms/DateTimeInput.vue";

    import formHandle from "./composables_form";
    import {eventColor} from "./composables_booking";

    export default {
        props: {
            form: Object,
            date: String,
            permissions: Object,
            booking: Object,
            data: Object,
            urlName: String,
            timeToggle: {
                type: Boolean,
                defaultt: false,
            },
            bookingTypes: Object,
            noRepeat: {
                type: Boolean,
                default: false,
            },
            resources: [Array, Boolean],
            autoEdit: {
                type: Boolean,
                default: true,
            }
        },
        emits: ["refresh", "mounted"],
        components: {DialogHeader, ModelAutocomplete, DateTimeInput},
        setup(props, {emit}){
            const {
                form: bookingForm, date, data: initData, booking,
                permissions, urlName, timeToggle, bookingTypes, autoEdit
            } = toRefs(props);
            const duration = ref(booking.value === null || booking.value.duration < 48 ? true : false);
            const useEndDate = computed(function(){
                return !duration.value || data.value.whole_day;
            });

            const bookingFormEl = ref(null);
            const manualEdit = ref(booking.value === null || initData.value._move ? true : autoEdit.value);
            const ireadonly = computed(function(){
                let res = false;
                if(booking.value?.external){
                    return true;
                }
                if(booking.value){
                    const bt = bookingTypes.value[booking.value.type];
                    if(booking.rejected){
                        return true;
                    }
                    if(!permissions.value.administrate){
                        if(bt.type == 'request'){
                            return !permissions.value.modify_request;
                        }
                        if(bt.type == 'booking'){
                            return !(
                                (booking.value.user == permissions.value.user_id && permissions.value.book)
                                || permissions.value.modify_others
                            );
                        }
                        else{
                            return true;
                        }
                    }
                }
                return res;
            });

            const readonly = computed(function(){
                return ireadonly.value || !manualEdit.value;
            });


            const {
                data, errors, confirmBooking,
                periodOptions, submitLoading, fields, dateLimit, deleteEvent, cancelEvent,
                syncDuration, syncEndTime, approve, updateEndTime
            } = formHandle(bookingForm, date, initData, booking, readonly, bookingFormEl, urlName, emit);

            const bookingType = computed(function(){
                return bookingTypes.value[data.value.type];
            });


            if(timeToggle.value !== null){
                data.value.whole_day = timeToggle.value;
            }

            // const fields = fieldsCfg();
            const slotAttrs = ref({
                data, errors, fields, readonly, booking
            });

            async function BFChanged(){
                await nextTick();
                if(useEndDate.value){
                    if(data.value.whole_day){
                        syncDuration(data.value.booked_to);
                    }
                }
                else{
                    syncEndTime(data.value.duration);
                }
            }

            const rmNoLabel = computed(function(){
                return permissions.value.administrate && !readonly.value;
            });

            const approveButtons = computed(function(){
                if(booking.value?.external){
                    return false;
                }
                return bookingType.value.type == 'request' && permissions.value.approve && booking.value;
            });

            onMounted(function(){
                emit("mounted", booking.value);
            });

            return {
                formData: data, errors, fields, bookingFormEl, eventColor, slotAttrs, submitLoading, readonly,
                confirmBooking, periodOptions, duration, useEndDate, dateLimit,
                deleteEvent: function(){deleteEvent(booking.value.id)}, cancelEvent: function(){cancelEvent(booking.value.id)},
                syncDuration, syncEndTime, BFChanged, approve, updateEndTime, bookingType, rmNoLabel, approveButtons,
                ireadonly, manualEdit
            };

        }
    }
</script>

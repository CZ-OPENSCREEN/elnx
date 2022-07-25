<template>
    <div class="q-pt-sm">
        <div class="q-mx-sm q-mb-sm q-gutter-sm flex items-center">
            <q-btn label="< Back" @click="currentDay=null" v-if="currentDay !== null" />
            <q-btn @click="goToday" label="Today" />
            <q-btn @click="goPrev" label="< Prev" />
            <q-btn @click="goNext" label="Next >" />
            <span v-if="currentDay" class="text-h6 q-ml-lg">{{new Date(currentDay).toDateString()}}</span>
            <span v-else class="text-h6">{{monthLabel}}</span>
        </div>
        <q-calendar-resource
            v-if="currentDay"
            v-model="currentDay"
            v-model:model-resources="devices"
            resource-key="id" resource-label="label" ref="calendar"
            hour24-format :interval-minutes="60"
            :cell-width="80" bordered @click-time="clickTime"
            hoverable animated :resource-min-height="40"
        >
            <template #resource-intervals="{scope}">
                <template
                  v-for="(event, index) in getDayEvents(scope)"
                  :key="index"
                >
                    <q-chip
                        color="primary" square text-color="white" style="margin: 0;"
                        :label="`${event.username}: ${event.label}`"
                        :style="dayEventStyle(event)" clickable @click="modifyEvent(event)"
                        v-bind="event.attrs"
                    />
                </template>
            </template>
        </q-calendar-resource>
        <q-calendar-month
            v-else :weekdays="[1,2,3,4,5,6,0]"
            bordered ref="calendar" v-model="currentMonth"
            @click-day="clickDay" animated :day-min-height="90"
        >
            <template #day="{scope: {timestamp}}">
                <template v-for="evt in monthOverview(timestamp)" :key="timestamp">
                    <!-- <div class="q-px-sm">
                        Devices: {{evt.devices.length}} <br>
                        Bookings: {{evt.bookings}} <br>
                        Hours: {{evt.time}}
                    </div> -->
                    <div class="flex justify-around">
                        <span>
                            <q-icon name="fa fa-cog" color="primary" size="xs">
                            </q-icon>
                            {{evt.devices.length}}
                            <q-tooltip>Devices</q-tooltip>
                        </span>
                        <span>
                            <q-icon name="fa fa-hourglass-half" color="primary" size="xs">
                            </q-icon>
                            {{evt.time}}
                            <q-tooltip>Total time [hours]</q-tooltip>
                        </span>
                        <span>
                            <q-icon name="fa fa-calendar-day" color="primary" size="xs">
                            </q-icon>
                            {{evt.bookings}}
                            <q-tooltip>Number of bookings</q-tooltip>
                        </span>
                    </div>
                </template>
            </template>
        </q-calendar-month>

        <q-dialog :model-value="bookingData !== null" @hide="bookingData=null;" no-refocus>
            <q-card>
                <dialog-header>Book {{currentResource}} on {{new Date(bookingData.date).toDateString()}}</dialog-header>
                <q-card-section>
                    <form ref="bookingFormEl" @submit.prevent="confirmBooking">
                        <input type="hidden" v-for="f in ['device']" v-bind="fieldCfg(f)">
                        <div class="row">
                            <q-input class="col-6" v-bind="fieldCfg('date')">
                                <template #prepend>
                                    <q-btn flat round icon="fa fa-calendar" color="primary">
                                        <q-popup-proxy cover>
                                            <q-date v-model="bookingData.date" mask="YYYY-MM-DD"></q-date>
                                        </q-popup-proxy>
                                    </q-btn>
                                </template>
                            </q-input>
                            <q-input class="col-6" v-bind="fieldCfg('start')" mask="time" :rules="['time']">
                                <template #prepend>
                                    <q-btn round flat color="primary" icon="fa fa-clock">
                                        <q-popup-proxy cover>
                                            <q-time v-model="bookingData.start" format24h>
                                                <div class="row items-center justify-end">
                                                    <q-btn v-close-popup label="Close" color="primary" flat />
                                                </div>
                                            </q-time>
                                        </q-popup-proxy>
                                    </q-btn>
                                </template>
                            </q-input>
                        </div>
                        <div class="row">
                            <q-input
                                v-bind="fieldCfg('duration')" step="0.5" class="col-6"
                            ></q-input>
                            <q-input class="col-6" v-bind="fieldCfg('label')"></q-input>
                        </div>
                        <model-autocomplete v-bind="fieldCfg('project')"></model-autocomplete>
                        <model-autocomplete
                            :disable="!bookingData.project?.value" v-bind="fieldCfg('experiment')"
                            :prefilter="experimentPrefilter"
                        ></model-autocomplete>
                        <div class="flex justify-end q-mt-lg">
                            <q-btn label="Delete booking" color="secondary" @click="deleteEvent(bookingData.id)" v-if="bookingData.id" class="q-mr-md" />
                            <q-btn type="submit" :label="`${bookingData.id ? 'Modify' : 'Create'} booking`" color="primary" />
                        </div>
                    </form>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<style src="@quasar/quasar-ui-qcalendar/dist/QCalendarMonth.min.css"></style>
<style src="@quasar/quasar-ui-qcalendar/dist/QCalendarResource.min.css"></style>

<script>
    import {ref, computed, toRefs, watch} from "vue";
    import {QCalendarMonth, QCalendarResource} from '@quasar/quasar-ui-qcalendar/src/index.js';

    import DialogHeader from "/src/components/DialogHeader";
    import {hasKey} from "/src/utils";
    import ModelAutocomplete from "/src/components/forms/ModelAutocomplete";

    import {common, day, month} from "./composables";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        components: {
            QCalendarMonth, QCalendarResource, DialogHeader, ModelAutocomplete
        },
        props: ["bookingForm"],
        setup(props){
            const {bookingForm} = toRefs(props);
            
            const calendar = ref(null);
            const bookingFormEl = ref(null);

            const {
                devices, urlsPromise, goToday, goNext, goPrev
            } = common(calendar);

            const {
                modelValue: currentDay, events: dayBookings, getBookings: getDayBookings, clickTime,
                data: bookingData, fieldCfg, getStyle: dayEventStyle, getEvents: getDayEvents,
                confirmBooking, modifyEvent, deleteEvent, currentResource
            } = day(bookingForm, devices, bookingFormEl);
            const {modelValue: currentMonth, events: monthBookings, getBookings: getMonthBookings} = month();


            function clickDay({scope}){
                currentDay.value = scope.timestamp.date;
            }

            const monthLabel = computed(function(){
                const d = new Date(currentMonth.value);
                return `${d.toLocaleString('default', {month: 'long'})} ${d.getFullYear()}`;
            });

            function monthOverview(timestamp){
                if(hasKey(monthBookings.value, timestamp.date)){
                    return [monthBookings.value[timestamp.date]];
                }
                else{
                    return [];
                }
            }

            const experimentPrefilter = computed(function(){
                const proj = bookingData.value.project;
                if(proj && proj.value){
                    return {project_id: proj.value};
                }
                return null;
            });

            return {
                // local
                clickTime, calendar, clickDay, monthLabel, bookingFormEl, monthOverview, experimentPrefilter,
                // common
                goToday, goNext, goPrev, devices, 
                // day
                currentDay, getDayEvents, bookingData, fieldCfg, confirmBooking, dayEventStyle, currentResource, modifyEvent, deleteEvent,
                // month
                currentMonth
                
            }
        }
    }
</script>
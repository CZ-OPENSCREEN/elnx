<template>
    <div class="q-pa-md">
        <div class="q-mb-sm flex items-center justify-between">
            <span v-if="currentDay" class="sx-title">{{new Date(currentDay).toDateString()}}</span>
            <span v-else class="sx-title">{{monthLabel}}</span>
            <div class="flex grid-gap-025">
                <!-- <q-btn label="< Back" @click="currentDay=null" v-if="currentDay !== null" /> -->
                <q-btn color="accent" class="text-weight-bold" @click="goToday" label="Today" />
                <q-btn color="primary" @click="goPrev" label="< Prev" />
                <q-btn color="primary" @click="goNext" label="Next >" />
            </div>
        </div>
        <q-calendar-month
            :weekdays="[1,2,3,4,5,6,0]" mode="month"
            bordered ref="calendar" v-model="currentDay"
            @click-day="clickDay" animated :day-min-height="90"
            :day-max-height="90"
        >
            <template #day="{scope: {timestamp}}">
                <q-chip v-for="b in monthDevices(timestamp)" :label="`${b.device.label}`" dense class="q-ma-xs">
                </q-chip>
                <!-- <template v-for="evt in monthOverview(timestamp)" :key="timestamp">
                    <div class="flex justify-around">
                        <template v-if="evt.bookings">
                            <span>
                                <q-icon name="fa fa-cog" color="primary" size="xs" />
                                {{evt.devices.length}}
                                <q-tooltip>Devices</q-tooltip>
                            </span>
                            <span>
                                <q-icon name="fa fa-hourglass-half" color="primary" size="xs" />
                                {{evt.time}}
                                <q-tooltip>Total time [hours]</q-tooltip>
                            </span>
                            <span>
                                <q-icon name="fa fa-calendar-day" color="primary" size="xs" />
                                {{evt.bookings}}
                                <q-tooltip>Number of bookings</q-tooltip>
                            </span>
                        </template>
                        <span v-if="evt.failure">
                            <q-icon name="fa fa-exclamation-triangle" color="negative" size="xs" />
                            {{evt.failure}}
                            <q-tooltip>
                                Device failure
                                <template v-if="evt.failure_details">
                                    <div :key="idx" v-for="(d, idx) in evt.failure_details">
                                        {{d}}
                                    </div>
                                </template>
                            </q-tooltip>
                        </span>
                        <span v-if="evt.maintenance">
                            <q-icon name="fa fa-wrench" color="positive" size="xs" />
                            {{evt.maintenance}}
                            <q-tooltip>
                                Device maintenance
                                <template v-if="evt.maintenance_details">
                                    <div :key="idx" v-for="(d, idx) in evt.maintenance_details">
                                        {{d}}
                                    </div>
                                </template>
                            </q-tooltip>
                        </span>
                        <span v-if="evt.requests">
                            <q-icon name="fa fa-flag-alt" color="info" size="xs" />
                            {{evt.requests}}
                            <q-tooltip>
                                Booking requests
                            </q-tooltip>
                        </span>
                    </div>
                </template> -->
            </template>
        </q-calendar-month>
        <resource-planner v-if="devicesResource.length" :resources="devicesResource" @click-time="clickTime" class="q-mt-lg">
             <template #resource-intervals="scope">
                    <template
                      v-for="(event, index) in getDayEvents(scope)"
                      :key="index"
                    >
                        <q-chip
                            :color="eventColor(event)" square text-color="white" style="margin: 0;"
                            :label="event.chipLabel"
                            :style="dayEventStyle(event)" @click="modifyEvent(event)"
                            v-bind="event.attrs"
                            :clickable="event.event.type != 'groupSpan'"
                        >
                            <q-tooltip>
                                <div>{{event.user || event.username}}</div>
                                <div>{{event.project}}</div>
                            </q-tooltip>
                        </q-chip>
                    </template>
                </template>
        </resource-planner>
        <!-- <q-calendar mode="month"></q-calendar> -->
        <!-- <div>
            <q-calendar
                v-model="currentDay" class="q-mt-lg" mode="resource"
                v-model:model-resources="devicesResource"
                resource-key="id" resource-label="label" ref="calendar-day"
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
                            :color="eventColor(event)" square text-color="white" style="margin: 0;"
                            :label="event.username || event.label ?  `${event.username}: ${event.label}` : null"
                            :style="dayEventStyle(event)" @click="modifyEvent(event)"
                            v-bind="event.attrs"
                            :clickable="event.event.type != 'groupSpan'"
                        />
                    </template>
                </template>
            </q-calendar>
        </div> -->


        <q-page-sticky position="bottom-right" :offset="[18, 18]">
            <q-btn fab icon="fa fa-plus" color="accent" @click="addBooking">
                <q-tooltip>Add new booking</q-tooltip>
            </q-btn>
          </q-page-sticky>

        <q-dialog :model-value="bookingData !== null" @hide="bookingData=null;" no-refocus>
            <q-card>
                <!-- <dialog-header>Book {{currentResource}} on {{new Date(bookingData.booked_from).toDateString()}}</dialog-header> -->
                <dialog-header>Book on {{new Date(bookingData.booked_from).toDateString()}}</dialog-header>
                <q-card-section>
                    <form ref="bookingFormEl" @submit.prevent="confirmBooking">
                        <div class="flex items-center" v-if="!readonly && permissions.changeUser">
                            <q-btn label="Change user" dense @click="changeUser=!changeUser" flat></q-btn>
                            <model-autocomplete class="q-ml-md" v-if="changeUser" v-bind="fields.user"></model-autocomplete>
                        </div>
                        <q-select
                            v-model="bookingDevice" option-value="id" use-chips multiple options-selected-class="text-accent"
                            label="Devices" use-input @filter="deviceFilter" :options="deviceOptions" :readonly="Boolean(bookingData.id)"
                            :error="deviceError !== null" :error-message="deviceError"
                        ></q-select>
                        <input type="hidden" v-for="f in ['device', 'group']" v-bind="fields[f]">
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
                        <template v-if="['booking', 'request'].indexOf(bookingData.type) >= 0">
                            <model-autocomplete :readonly="readonly" v-bind="fields.project"></model-autocomplete>
                            <model-autocomplete
                                :disable="!bookingData.project?.value" v-bind="fields.experiment"
                                :prefilter="experimentPrefilter" :readonly="readonly"
                            ></model-autocomplete>
                        </template>
                        <div v-if="bookingData.type != 'failure'">
                            <q-toggle label="Repeat" v-bind="fields.repeat" :disable="readonly"></q-toggle>
                            <div v-if="bookingData.repeat">
                                <q-select :readonly="readonly" v-bind="fields.period"></q-select>
                                <q-input :readonly="readonly" type="number" v-bind="fields.repetitions"></q-input>
                                <!-- <date-time-input
                                    v-bind="fieldCfg('repeat_end')"
                                    :date-props="{options: dateLimit}" clearable
                                ></date-time-input> -->
                            </div>
                        </div>
                        <div class="flex justify-between q-mt-lg">
                            <div v-if="bookingData.type == 'request' && permissions.approve && bookingData.id">
                                <q-btn color="positive" icon="fa fa-check" round class="q-mr-md" @click="approve(true)">
                                    <q-tooltip>Approve</q-tooltip>
                                </q-btn>
                                <q-btn color="negative" icon="fa fa-times" round @click="approve(false)">
                                    <q-tooltip>Reject</q-tooltip>
                                </q-btn>
                            </div>
                            <div v-else></div>
                            <div v-if="!readonly">
                                <q-btn label="Delete booking" color="secondary" @click="deleteEvent(bookingData.id)" v-if="bookingData.id" class="q-mr-md" />
                                <q-btn
                                    type="submit" :label="`${bookingData.id ? 'Modify' : 'Create'} ${bookingData.type}`"
                                    :color="eventColor({event: {type: bookingData.type}})"
                                />
                            </div>
                            <div v-else></div>
                        </div>
                    </form>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<style src="@quasar/quasar-ui-qcalendar/dist/QCalendarMonth.min.css"></style>
<!-- <style src="@quasar/quasar-ui-qcalendar/dist/QCalendarResource.min.css"></style>
<style src="@quasar/quasar-ui-qcalendar/dist/QCalendar.min.css"></style> -->

<!-- <style>
    :root {
        --calendar-resources-width: 160px;
    }
</style> -->

<script>
    import {ref, computed, toRefs, watch} from "vue";
    // import {QCalendarMonth, QCalendarResource, today} from '@quasar/quasar-ui-qcalendar/src/index.js';
    import {QCalendarMonth, today} from '@quasar/quasar-ui-qcalendar/src/index.js';

    import DialogHeader from "/src/screenx/components/DialogHeader";
    import {hasKey} from "/src/screenx/utils";
    import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    import DateTimeInput from "/src/screenx/components/forms/DateTimeInput";

    import ResourcePlanner from "./ResourcePlanner";
    import {common, day, month} from "./composables";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        // components: {
        //     QCalendarMonth, QCalendarResource, DialogHeader, ModelAutocomplete, DateTimeInput
        // },
        components: {
            QCalendarMonth, DialogHeader, ModelAutocomplete, DateTimeInput, ResourcePlanner
        },
        props: ["bookingForm", "permissions", "initDay", "initMonth"],
        setup(props){
            const {bookingForm, permissions, initDay, initMonth} = toRefs(props);
            
            const calendar = ref(null);
            const bookingFormEl = ref(null);
            const currentDay = ref(today());
            const duration = ref(true);

            const {
                devices, urlsPromise, goToday, goNext, goPrev
            } = common(calendar);

            const {
                events: monthBookings, getBookings: getMonthBookings,
            } = month(currentDay);
            const {
                events: dayBookings, getBookings: getDayBookings, clickTime,
                data: bookingData, fieldCfg, fieldsCfg, getStyle: dayEventStyle, getEvents: getDayEvents,
                confirmBooking, modifyEvent, deleteEvent, currentResource, eventColor, readonly, approve,
                deviceOptions, deviceFilter, bookingDevice, deviceError, resourceMap
            } = day(currentDay, bookingForm, devices, permissions, bookingFormEl, getMonthBookings);

            // console.log(currentMonth.value);

            if(initDay.value){
                currentDay.value = initDay.value;
            }

            const devicesResource = computed(function(){
                const res = [];
                if(currentDay.value){
                    for(const device of devices.value){
                        // console.log(device);
                        if(device.type == "device"){
                            if(hasKey(dayBookings.value, device.id)){
                                res.push(device)
                            }
                        }
                        else{
                            const children = [];
                            for(const gdevice of device.children){
                                if(hasKey(dayBookings.value, gdevice.id)){
                                    children.push(gdevice);
                                }
                            }
                            if(children.length || hasKey(dayBookings.value, device.id)){
                                const grp = {...device, children};
                                res.push(grp);
                            }
                        }
                    }
                    dayBookings.value;
                }
                return res;
            });

            function clickDay({scope}){
                currentDay.value = scope.timestamp.date;
            }

            const monthLabel = computed(function(){
                const d = new Date(currentDay.value);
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

            watch(currentDay, function(val){
                if(val === null){
                    getMonthBookings();
                }
            });

            const useEndDate = computed(function(){
                // return bookingData.value.type != "booking" && !duration.value;
                return !duration.value;
            });

            function dateLimit(date){
                return date.replaceAll("/", "-") > bookingData.value.booked_from;
            }

            function addBooking(){
                bookingDevice.value = [];
                clickTime({
                    scope: {
                        time: "12:00:00",
                    }
                })
            }

            function monthDevices(timestamp){
                const res = [];
                const evts = monthBookings.value[timestamp.date];
                if(evts){
                    for(const did of Object.keys(evts)){
                        const device = resourceMap.value[did];
                        if(device){
                            const bookings = evts[did];
                            for(const booking of bookings){
                                res.push({
                                    device, booking
                                });
                            }
                        }
                    }
                }
                const sorted = res.sort(function({date: da, time: ta}, {date: db, time: tb}){
                    if(da == db){
                        if(ta < tb){
                            return -1;
                        }
                        else if(ta > tb){
                            return 1
                        }
                        return 0;
                    }
                    else{
                        if(da < db){
                            return -1;
                        }
                        return 0;
                    }
                });
                return sorted;
            }

            return {
                // local
                clickTime, calendar, clickDay, monthLabel, bookingFormEl, monthOverview,
                experimentPrefilter, duration, useEndDate, dateLimit, devicesResource,
                addBooking, bookingDevice, deviceOptions, deviceFilter, fields: fieldsCfg(),
                // common
                goToday, goNext, goPrev, devices, 
                // day
                currentDay, getDayEvents, bookingData, fieldCfg, confirmBooking, dayEventStyle, approve,
                currentResource, modifyEvent, deleteEvent, eventColor, changeUser: ref(false), readonly, deviceError,
                // month
                monthBookings, monthDevices
                
            }
        },
    }
</script>
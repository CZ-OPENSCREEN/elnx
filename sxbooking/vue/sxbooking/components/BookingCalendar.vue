<template>
    <div class="q-pa-md booking-calendar">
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
            :day-max-height="90" @wheel.prevent="onWheel"
        >
            <template #day="{scope: {timestamp}}">
                <q-chip
                    v-for="{booking, device, time, mine} in monthDevices(timestamp)"
                    dense class="month-chip text-white" :color="eventColor({event: booking})"
                >
                    <q-avatar icon="fa fa-star" :class="`text-${booking.type == 'maintenance' ? 'primary' : 'accent'}`" v-if="mine"></q-avatar>
                    <q-avatar icon="fa fa-exclamation-triangle" class="text-warning" v-if="booking.room_restriction">
                        <q-tooltip>{{booking.restriction_label}}</q-tooltip>
                    </q-avatar>
                    {{device.label}} {{time.start}}-{{time.end}}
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
                            class="resource-chip"
                            :style="dayEventStyle(event)" @click="modifyEvent(event)"
                            v-bind="event.attrs"
                            :clickable="event.event.type != 'groupSpan'"
                        >
                            <q-avatar icon="fa fa-star" :class="`text-${event.event.type == 'maintenance' ? 'primary' : 'accent'}`" class="q-mr-none" v-if="event.event.userid == userId"></q-avatar>
                            <q-avatar v-if="event.event.room_restriction" icon="fa fa-exclamation-triangle" class="text-warning">
                                <q-tooltip>{{event.event.restriction_label}}</q-tooltip>
                            </q-avatar>
                            <span>
                                {{event.chipLabel}}
                                <q-tooltip>
                                    <div>{{event.user || event.username}}</div>
                                    <div>{{event.project}}</div>
                                    <div>{{durationTooltip(event.event)}}</div>
                                    <div v-if="event.event.period">{{repTooltip(event.event)}}</div>
                                </q-tooltip>
                            </span>
                        </q-chip>
                    </template>
                </template>
        </resource-planner>

        <q-page-sticky position="bottom-right" :offset="[18, 18]">
            <q-btn fab icon="fa fa-plus" color="accent" @click="addBooking">
                <q-tooltip>Add new booking</q-tooltip>
            </q-btn>
          </q-page-sticky>

        <q-dialog :model-value="bookingData !== null" @hide="bookingData=null;" no-refocus>
            <q-card class="booking-dialog">
                <!-- <dialog-header>Book {{currentResource}} on {{new Date(bookingData.booked_from).toDateString()}}</dialog-header> -->
                <dialog-header>{{bookingData.id ? 'Modify' : 'Create'}} booking</dialog-header>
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
                            <model-autocomplete
                                :readonly="readonly" v-bind="fields.project"
                                :autocomplete-extra="{
                                    serializer_params: JSON.stringify({include: ['roles']}),
                                    serializer: 'sxassay.api.serializers.ProjectSerializer'
                                }"
                                :processOptions="projectSort" keep-object
                            ></model-autocomplete>
                            <model-autocomplete
                                :disable="!bookingData.project?.value" v-bind="fields.experiment"
                                :prefilter="experimentPrefilter" :readonly="readonly"
                            ></model-autocomplete>
                        </template>
                        <div v-if="bookingData.type != 'failure'">
                            <q-toggle label="Repeat" v-bind="fields.repeat" :disable="readonly"></q-toggle>
                            <div v-if="bookingData.repeat">
                                <q-select :readonly="readonly" v-bind="{...fields.period, options: periodOptions}"></q-select>
                                <div class="flex">
                                    <div class="q-mt-md"><b>End</b></div>
                                    <q-toggle :disable="readonly" v-bind="fields.endless"></q-toggle>
                                    <q-input :readonly="readonly" :disable="fields.endless.modelValue" type="number" v-bind="fields.repetitions" class="q-ml-md col-grow"></q-input>
                                </div>
                            </div>
                        </div>
                        <div>
                            <q-toggle v-bind="fields.room_restriction"></q-toggle>
                            <q-input v-if="bookingData.room_restriction" v-bind="fields.restriction_label"></q-input>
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

<style scoped>
    .month-chip{
        font-size: 0.7em;
        margin: 2px;
    }

    .resource-chip{
        font-size: .8em;
        top: 50%;
        height: 70%;
        transform: translate(0, -50%);
    }

    .booking-dialog{
        min-width: 650px;
    }

</style>


<script>
    import {ref, computed, toRefs, watch} from "vue";
    import {date, debounce} from "quasar";
    import {QCalendarMonth, today} from '@quasar/quasar-ui-qcalendar/src/index.js';

    import DialogHeader from "/src/screenx/components/DialogHeader";
    import {hasKey, keySort} from "/src/screenx/utils";
    import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    import DateTimeInput from "/src/screenx/components/forms/DateTimeInput";

    import ResourcePlanner from "./ResourcePlanner";
    import {common, day, month} from "./composables";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        components: {
            QCalendarMonth, DialogHeader, ModelAutocomplete, DateTimeInput, ResourcePlanner
        },
        props: ["bookingForm", "permissions", "initDay", "initEvent"],
        setup(props){
            const {bookingForm, permissions, initDay, initEvent} = toRefs(props);
            
            const calendar = ref(null);
            const bookingFormEl = ref(null);
            const currentDay = ref(today());
            const duration = ref(true);

            const {
                devices, urlsPromise, goToday, goNext, goPrev
            } = common(calendar);

            const {
                bookings, getBookings,
            } = month(currentDay, initDay);
            const {
                clickTime,
                data: bookingData, fieldCfg, fieldsCfg, getStyle: dayEventStyle, getEvents: getDayEvents,
                confirmBooking, modifyEvent, deleteEvent, currentResource, eventColor, readonly, approve,
                deviceOptions, deviceFilter, bookingDevice, deviceError, resourceMap
            } = day(currentDay, bookingForm, devices, permissions, bookingFormEl, getBookings, bookings, initEvent);


            if(initDay.value){
                currentDay.value = initDay.value;
            }

            const devicesResource = computed(function(){
                const res = [];
                if(currentDay.value && bookings.value){
                    const dayBookings = bookings.value[currentDay.value];
                    if(dayBookings){
                        for(const device of devices.value){
                            if(device.type == "device"){
                                if(hasKey(dayBookings, device.id)){
                                    res.push(device)
                                }
                            }
                            else{
                                const children = [];
                                for(const gdevice of device.children){
                                    if(hasKey(dayBookings, gdevice.id)){
                                        children.push(gdevice);
                                    }
                                }
                                if(children.length || hasKey(dayBookings, device.id)){
                                    const grp = {...device, children};
                                    res.push(grp);
                                }
                            }
                        }
                    }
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

            // function monthOverview(timestamp){
            //     if(hasKey(bookings.value, timestamp.date)){
            //         return [bookings.value[timestamp.date]];
            //     }
            //     else{
            //         return [];
            //     }
            // }

            const experimentPrefilter = computed(function(){
                const proj = bookingData.value.project;
                if(proj && proj.value){
                    return {project_id: proj.value};
                }
                return null;
            });

            // watch(currentDay, function(val){
            //     if(val === null){
            //         getBookings();
            //     }
            // });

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
                if(!bookings.value){
                    return res;
                }
                const evts = bookings.value[timestamp.date];
                if(evts){
                    for(const did of Object.keys(evts)){
                        const device = resourceMap.value[did];
                        if(device){
                            const bookings = evts[did];
                            for(const booking of bookings){
                                const time = {
                                    start: booking.date.getDate() < timestamp.day ? "00:00" : date.formatDate(booking.date, "HH:mm"),
                                    end: booking.end.getDate() > timestamp.day ? "23:59" : date.formatDate(booking.end, "HH:mm"),
                                };

                                res.push({
                                    device, booking, time, mine: booking.userid == window.USER.pk,
                                });
                            }
                        }
                    }
                }
                res.sort(keySort(x=>x.booking.date));
                return res;
            }

            function projectSort(options){
                options.sort(keySort(function(opt){
                    const res = [opt.label.toLowerCase()];
                    const myId = window.USER.pk;
                    let involved = false;
                    if(opt.object){
                        for(const r of opt.object.roles){
                            if(r.user.pk == myId){
                                involved = true;
                                break;
                            }
                        }
                    }
                    res.unshift(involved ? 0 : 1);
                    return res;
                }))
                return options;
            }
            const fields = fieldsCfg();
            function dayOrd(date){
                return Math.floor((date.getDate() - 1) / 7) + 1;;
            }

            const period2label = computed(function(){
                const res = {};
                for(const opt of bookingForm.value.fileds.period.options){
                    res[opt.value] = opt.label;
                }
                return res;
            });

            function repPeriodLabel(val, dayVal){
                if(val.startsWith('monthly')){
                    switch(val){
                        case "monthly":
                            return `Monthly ${dayVal.getDate()}. day`;
                        case "monthly_ord":
                            return `Monthly every ${dayOrd(dayVal)}. ${date.formatDate(dayVal, 'dddd')}`;
                        case "monthly_last":
                            return `Monthly every last ${date.formatDate(dayVal, 'dddd')}`;
                    }   
                }
                return period2label[val];
            }

            const periodOptions = computed(function(){
                const res = [];
                const dayVal = new Date(bookingData.value.booked_from);
                for(const opt of fields.period.options){
                    if(opt.value.startsWith('monthly')){
                        switch(opt.value){
                            case "monthly":
                                // res.push({...opt, label: `Monthly ${dayVal.getDate()}. day`});
                                res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
                                break;
                            case "monthly_ord":
                                const ord = dayOrd(dayVal);
                                if(ord < 5){
                                    // res.push({...opt, label: `Monthly every ${ord}. ${date.formatDate(dayVal, 'dddd')}`});
                                    res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
                                }
                                break;
                            case "monthly_last":
                                const dcheck = new Date(dayVal.getTime() + 7 * 24 * 60 * 60 * 1000);
                                if(dayVal.getMonth() != dcheck.getMonth()){
                                    // res.push({...opt, label: `Monthly every last ${date.formatDate(dayVal, 'dddd')}`});
                                    res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
                                }
                                break;
                        }   
                    }
                    else{
                        res.push(opt);
                    }

                }
                return res;
            });

            const booked_from = computed(function(){
                return bookingData.value?.booked_from;
            });

            watch(booked_from, function(val){
                if(
                    bookingData.value?.period == "monthly_last"
                    && periodOptions.value.filter(x=>x.value == "monthly_last").length == 0
                ){
                    bookingData.value.period = "monthly_ord"
                }

                if(bookingData.value?.period == "monthly_ord" && dayOrd(new Date(val)) > 4){
                    bookingData.value.period = "monthly_last";
                }
            });

            function onWheel(evt){
                if(evt.deltaY > 0){
                    goNext();
                }
                else{
                    goPrev();
                }
            }

            function durationTooltip(evt){
                if(evt.date.getDate() == evt.end.getDate()){
                    return `${date.formatDate(evt.date, "HH:mm")} - ${date.formatDate(evt.end, "HH:mm")}`;
                }
                else{
                    return `${event.date.toLocaleString()} - ${event.end.toLocaleString()}`;
                }
            }

            function repTooltip(evt){
                return repPeriodLabel(evt.period, evt.date);
            }


            return {
                // local
                clickTime, calendar, clickDay, monthLabel, bookingFormEl, // monthOverview,
                experimentPrefilter, duration, useEndDate, dateLimit, devicesResource,
                addBooking, bookingDevice, deviceOptions, deviceFilter, fields,
                projectSort, userId: window.USER.pk, onWheel: debounce(onWheel, 300, true),
                durationTooltip, repTooltip,
                // common
                goToday, goNext, goPrev, devices, 
                // day
                currentDay, getDayEvents, bookingData, fieldCfg, confirmBooking, dayEventStyle, approve,
                currentResource, modifyEvent, deleteEvent, eventColor, changeUser: ref(false), readonly, deviceError,
                periodOptions,
                // month
                bookings, monthDevices
                
            }
        },
    }
</script>
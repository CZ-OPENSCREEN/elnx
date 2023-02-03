<template>
    <div class="q-pa-md">
        <div class="q-mb-sm flex items-center justify-between">
            <span v-if="currentDay" class="sx-title">{{new Date(currentDay).toDateString()}}</span>
            <span v-else class="sx-title">{{monthLabel}}</span>
            <div class="flex grid-gap-025">
                <q-btn label="< Back" @click="currentDay=null" v-if="currentDay !== null" />
                <q-btn color="accent" class="text-weight-bold" @click="goToday" label="Today" />
                <q-btn color="primary" @click="goPrev" label="< Prev" />
                <q-btn color="primary" @click="goNext" label="Next >" />
            </div>
        </div>
        <q-calendar-resource
            v-if="currentDay"
            v-model="currentDay"
            v-model:model-resources="devicesResource"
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
                        :color="eventColor(event)" square text-color="white" style="margin: 0;"
                        :label="event.username || event.label ?  `${event.username}: ${event.label}` : null"
                        :style="dayEventStyle(event)" @click="modifyEvent(event)"
                        v-bind="event.attrs"
                        :clickable="event.event.type != 'groupSpan'"
                    />
                </template>
            </template>
        </q-calendar-resource>

        <q-page-sticky position="bottom-right" :offset="[18, 18]" v-if="currentDay">
            <q-btn fab icon="fa fa-plus" color="accent" @click="addBooking">
                <q-tooltip>Add new booking</q-tooltip>
            </q-btn>
          </q-page-sticky>
        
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
                </template>
            </template>
        </q-calendar-month>

        <q-dialog :model-value="bookingData !== null" @hide="bookingData=null;" no-refocus>
            <q-card>
                <!-- <dialog-header>Book {{currentResource}} on {{new Date(bookingData.booked_from).toDateString()}}</dialog-header> -->
                <dialog-header>Book on {{new Date(bookingData.booked_from).toDateString()}}</dialog-header>
                <q-card-section>
                    <form ref="bookingFormEl" @submit.prevent="confirmBooking">
                        <div class="flex items-center">
                            <q-btn label="Change user" dense @click="changeUser=!changeUser" flat></q-btn>
                            <model-autocomplete class="q-ml-md" v-if="changeUser" v-bind="fieldCfg('user')"></model-autocomplete>
                        </div>
                        <q-select
                            v-model="bookingDevice" option-value="id" use-chips multiple options-selected-class="text-accent"
                            label="Devices" use-input @filter="deviceFilter" :options="deviceOptions"
                        ></q-select>
                        <input type="hidden" v-for="f in ['device', 'group']" v-bind="fieldCfg(f)">
                        <q-select v-bind="fieldCfg('type')" v-if="permissions.administrate"></q-select>
                        <input type="hidden" v-bind="hiddenTypeCfg" v-else>
                        <date-time-input v-bind="fieldCfg('booked_from')"></date-time-input>
                        <date-time-input :date-props="{options: dateLimit}" v-if="useEndDate" v-bind="fieldCfg('booked_to')">
                            <template #after v-if="!readonly">
                                <q-btn flat dense icon="fa fa-sync" @click="duration=!duration">
                                    <q-tooltip>Switch duration / end date</q-tooltip>
                                </q-btn>
                            </template>
                        </date-time-input>

                        <div class="row">
                            <q-input
                                v-if="!useEndDate"
                                v-bind="fieldCfg('duration')" step="0.5" class="col-6"
                            >
                                <template #before v-if="bookingData.type != 'booking' && !readonly">
                                    <q-btn flat dense icon="fa fa-sync" @click="duration=!duration">
                                        <q-tooltip>Switch duration / end date</q-tooltip>
                                    </q-btn>
                                </template>
                            </q-input>
                            <q-input :class="{'col-6': !useEndDate, 'col': useEndDate}" v-bind="fieldCfg('label')"></q-input>
                        </div>
                        <template v-if="bookingData.type == 'booking'">
                            <model-autocomplete v-bind="fieldCfg('project')"></model-autocomplete>
                            <model-autocomplete
                                :disable="!bookingData.project?.value" v-bind="fieldCfg('experiment')"
                                :prefilter="experimentPrefilter"
                            ></model-autocomplete>
                        </template>
                        <div v-if="bookingData.type != 'failure'">
                            <q-toggle label="Repeat" v-bind="fieldCfg('repeat')" :disable="readonly"></q-toggle>
                            <div v-if="bookingData.repeat">
                                <q-select v-bind="fieldCfg('period')"></q-select>
                                <q-input type="number" v-bind="fieldCfg('repetitions')"></q-input>
                                <!-- <date-time-input
                                    v-bind="fieldCfg('repeat_end')"
                                    :date-props="{options: dateLimit}" clearable
                                ></date-time-input> -->
                            </div>
                        </div>
                        <div class="flex justify-between q-mt-lg">
                            <div v-if="bookingData.type == 'request' && permissions.approve">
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
<style src="@quasar/quasar-ui-qcalendar/dist/QCalendarResource.min.css"></style>

<style>
    :root {
        --calendar-resources-width: 160px;
    }
</style>

<script>
    import {ref, computed, toRefs, watch} from "vue";
    import {QCalendarMonth, QCalendarResource} from '@quasar/quasar-ui-qcalendar/src/index.js';

    import DialogHeader from "/src/screenx/components/DialogHeader";
    import {hasKey} from "/src/screenx/utils";
    import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    import DateTimeInput from "/src/screenx/components/forms/DateTimeInput";

    import {common, day, month} from "./composables";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        components: {
            QCalendarMonth, QCalendarResource, DialogHeader, ModelAutocomplete, DateTimeInput
        },
        props: ["bookingForm", "permissions"],
        setup(props){
            const {bookingForm, permissions} = toRefs(props);
            
            const calendar = ref(null);
            const bookingFormEl = ref(null);
            const duration = ref(true);

            const {
                devices, urlsPromise, goToday, goNext, goPrev
            } = common(calendar);

            const {
                modelValue: currentDay, events: dayBookings, getBookings: getDayBookings, clickTime,
                data: bookingData, fieldCfg, getStyle: dayEventStyle, getEvents: getDayEvents,
                confirmBooking, modifyEvent, deleteEvent, currentResource, eventColor, readonly, approve
            } = day(bookingForm, devices, permissions, bookingFormEl);
            const {
                modelValue: currentMonth, events: monthBookings, getBookings: getMonthBookings,
            } = month();

            const devicesResource = computed(function(){
                const res = [];
                if(currentDay.value){
                    for(const device of devices.value){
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

            watch(currentDay, function(val){
                if(val === null){
                    getMonthBookings();
                }
            });

            const useEndDate = computed(function(){
                return bookingData.value.type != "booking" && !duration.value;
            });

            function dateLimit(date){
                return date.replaceAll("/", "-") > bookingData.value.booked_from;
            }

            const hiddenTypeCfg = computed(function(){
                const res = fieldCfg('type');
                return {
                    name: res.name, value: res.modelValue,
                }
            });

            const bookingDevice = ref([]);

            watch(bookingDevice, function(val){
                const devs = [], groups = [];
                for(const v of val){
                    if(v.type == 'device'){
                        devs.push(v.pk);
                    }
                    else{
                        groups.push(v.pk);
                    }
                }
                bookingData.value.device = devs.join(",");
                bookingData.value.group = groups.join(",");

            });

            function addBooking(){
                // const cd = currentDay.value;
                // console.log(cd);
                // const timestamp = new Date(cd.getYear(), cd.getMonth(), cd.getDay());
                clickTime({
                    scope: {
                        timestamp: {date: currentDay.value, time: "00:00:00"}
                    }
                })
            }

            function deviceItem(d, g=null){
                let label = d.label;
                if(d.type == 'group'){
                    label = `${label} (group)`
                }
                else if(g){
                    label = `${label} (group: ${g.label})`;
                }
                return {
                    id: d.id,
                    label,
                    pk: d.pk,
                    type: d.type,
                }
            }


            function getDeviceOptions(filter=null){
                const res = [];

                function fltr(d){
                    if(filter){
                        return d.label.toLowerCase().includes(filter.toLowerCase());
                    }
                    return true;
                }

                for(const d of devices.value){
                    if(fltr(d)){
                        res.push(deviceItem(d));
                    }
                    if(d.children){
                        for(const ch of d.children){
                            if(fltr(ch)){
                                res.push(deviceItem(ch, d));
                            }
                        }
                    }
                }
                return res;
            }
            const deviceOptions = ref(getDeviceOptions());

            function deviceFilter(val, update){
                deviceOptions.value = getDeviceOptions(val);
                update();
            }


            return {
                // local
                clickTime, calendar, clickDay, monthLabel, bookingFormEl, monthOverview,
                experimentPrefilter, duration, useEndDate, dateLimit, hiddenTypeCfg, devicesResource,
                addBooking, bookingDevice, deviceOptions, deviceFilter,
                // common
                goToday, goNext, goPrev, devices, 
                // day
                currentDay, getDayEvents, bookingData, fieldCfg, confirmBooking, dayEventStyle, approve,
                currentResource, modifyEvent, deleteEvent, eventColor, changeUser: ref(false), readonly,
                // month
                currentMonth
                
            }
        },
    }
</script>
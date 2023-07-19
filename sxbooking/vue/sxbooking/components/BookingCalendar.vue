<template>
    <div class="q-pt-md q-px-md q-pb-lg booking-calendar">
        <div class="q-mb-sm grid-gap-025 flex items-center justify-between q-pa-sm bg-sx-light-gray">
            <!-- <span v-if="currentDay" class="sx-title">{{new Date(currentDay).toDateString()}}</span>
            <span v-else class="sx-title">{{monthLabel}}</span> -->
            <q-btn color="primary" @click="addBooking">
                <div class="flex items-center grid-gap-05">
                    <q-icon name="fas fa-plus-circle" color="accent"></q-icon>
                    <div>Add booking</div>
                </div>
            </q-btn>
            <div class="flex grid-gap-025">
                <q-btn color="sx-dark-gray" unelevated @click="goPrev" icon="fa fa-chevron-left">
                    <q-tooltip>Previous month</q-tooltip>
                </q-btn>
                <q-btn color="primary" :label="monthLabel" dense class="sx-title fw-500 q-py-none q-px-md">
                    <q-popup-proxy ref="dateSelect">
                        <q-date v-model="currentDay" mask="YYYY-MM-DD" :locale="{firstDayOfWeek: 1}" />
                    </q-popup-proxy>
                    <q-tooltip>Select date</q-tooltip>
                </q-btn>
                <!-- <span class="sx-title fw-500 text-sx-white bg-primary q-px-md">{{monthLabel}}</span> -->
                <q-btn color="sx-dark-gray" unelevated @click="goNext" icon-right="fa fa-chevron-right">
                    <q-tooltip>Next month</q-tooltip>
                </q-btn>
            </div>
            <div class="flex grid-gap-025">
                <!-- <q-btn color="primary" icon="fa fa-calendar-alt">
                    <q-popup-proxy ref="dateSelect">
                        <q-date v-model="currentDay" mask="YYYY-MM-DD" />
                    </q-popup-proxy>
                    <q-tooltip>Select date</q-tooltip>
                </q-btn> -->
                <q-btn color="sx-blue" class="text-weight-bold" @click="goToday" label="Today" />
            </div>
        </div>
        <div class="relative-position q-pa-sm bg-sx-light-gray">
            <div class="absolute-left drag-prev flex items-center justify-center" v-if="showDragmove" @dragenter="dbPrev">
                <q-icon name="fa fa-chevron-left" size="xl"></q-icon>
            </div>
            <div class="absolute-right drag-next flex items-center justify-center" v-if="showDragmove" @dragenter="dbNext">
                <q-icon name="fa fa-chevron-right" size="xl"></q-icon>
            </div>
            <q-calendar-month
                :weekdays="[1,2,3,4,5,6,0]" mode="month"
                bordered ref="calendar" v-model="currentDay"
                date-align="right" date-type="round"
                @click-day="clickDay" animated :day-min-height="90"
                :day-max-height="90" :day-class="getDayClass"
                :drop-func="onDrop" :drag-enter-func="onDragEnter" :drag-over-func="onDragOver"
            >
                <template #day="{scope: {timestamp}}">
                    <q-chip
                        v-for="{booking, resource, time, mine} in monthResources(timestamp)" :draggable="booking.userid == userId || permissions.modify_others ? 'true' : 'false'"
                        dense class="month-chip text-white" :color="eventColor({event: booking})"
                        @dragstart="onDragStart($event, booking, resource, timestamp)" @dragend="onDragEnd"
                    >
                        <q-avatar icon="fa fa-star" :class="`text-${booking.type == 'maintenance' ? 'primary' : 'accent'}`" v-if="mine"></q-avatar>
                        <q-avatar icon="fa fa-exclamation-triangle" class="text-warning" v-if="booking.room_restriction">
                            <q-tooltip>{{booking.restriction_label}}</q-tooltip>
                        </q-avatar>
                        {{resource.label}} {{time.start}}-{{time.end}}
                    </q-chip>
                </template>
            </q-calendar-month>
        </div>
        <q-menu v-model="moveMenu" :target="moveMenuTarget" no-parent-event v-if="moveMenuTarget" cover>
            <q-list>
                <q-item clickable v-close-popup @click="clone" :disable="!canClone">
                    <q-item-section avatar>
                        <q-icon name="far fa-copy"></q-icon>
                    </q-item-section>
                    <q-item-section>Copy</q-item-section>
                </q-item>
                <q-item clickable v-close-popup @click="move" :disable="!canMove">
                    <q-item-section avatar>
                        <q-icon name="fa fa-arrows"></q-icon>
                    </q-item-section>
                    <q-item-section>Move</q-item-section>
                </q-item>
            </q-list>
        </q-menu>
        
        <div v-if="dayResources.length" class="q-mt-md">
            <!-- <div class="sx-title fw-500 text-sx-white bg-primary q-px-md q-py-xs" style="width: fit-content;">
                <q-icon name="fas fa-circle" size="xs" color="accent" class="q-mr-sm"></q-icon>
                {{new Date(currentDay).toDateString()}}
            </div> -->
            <div class="q-mt-sm q-pa-sm bg-sx-light-gray">
                <resource-planner :resources="dayResources" :date="new Date(currentDay).toDateString()" @click-time="clickTime" class="bg-sx-white">
                     <template #resource-intervals="scope">
                            <template
                              v-for="(event, index) in getDayEvents(scope)"
                              :key="index"
                            >
                                <q-chip
                                    :color="eventColor(event)" text-color="white" style="margin: 0;"
                                    class="resource-chip"
                                    :style="{...dayEventStyle(event), ...event.style}" @click="modifyEvent(event)"
                                    v-bind="event.attrs"
                                    :clickable="event.event.type != 'groupSpan'"
                                >
                                    <q-avatar
                                        icon="fa fa-star" :class="`text-${event.event.type == 'maintenance' ? 'primary' : 'accent'}`"
                                        class="q-mr-none" v-if="event.event.userid == userId"
                                    />
                                    <q-avatar v-if="event.event.room_restriction" icon="fa fa-exclamation-triangle" class="text-warning" />
                                    <span>
                                        {{event.chipLabel}}
                                    </span>
                                    <q-tooltip>
                                        <div>{{event.user || event.username}} {{event.label || ''}}</div>
                                        <div v-if="event.event.project">{{event.event.project}}: {{event.event.project_name}}</div>
                                        <div v-if="event.event.experiment">{{event.event.experiment}}: {{event.event.experiment_name}}</div>
                                        <div v-if="event.event.room_restriction">
                                            <q-icon name="fa fa-exclamation-triangle" class="text-warning"></q-icon>
                                            {{event.event.restriction_label}}
                                        </div>
                                        <div>{{durationTooltip(event.event)}}</div>
                                        <div v-if="event.event.period">{{repTooltip(event.event)}}</div>
                                    </q-tooltip>
                                </q-chip>
                            </template>
                        </template>

                        <template #resource-intervals-narrow="scope">
                            <template
                              v-for="(event, index) in getDayEvents(scope)"
                              :key="index"
                            >
                                <q-chip
                                    :color="eventColor(event)" text-color="white"
                                    @click="modifyEvent(event)"
                                    v-bind="event.attrs" clickable
                                    v-if="event.event.type != 'groupSpan'"
                                >
                                    <q-avatar icon="fa fa-star" :class="`text-${event.event.type == 'maintenance' ? 'primary' : 'accent'}`" class="q-mr-none" v-if="event.event.userid == userId"></q-avatar>
                                    <q-avatar v-if="event.event.room_restriction" icon="fa fa-exclamation-triangle" class="text-warning">
                                        <q-tooltip>{{event.event.restriction_label}}</q-tooltip>
                                    </q-avatar>
                                    <span class="ellipsis">
                                        {{event.user || event.username}} {{event.label || ''}}
                                        {{event.project}}
                                        {{durationTooltip(event.event)}}
                                        <template v-if="event.event.period">
                                            {{repTooltip(event.event)}}
                                        </template>
                                    </span>
                                </q-chip>
                            </template>
                        </template>
                </resource-planner>
            </div>
        </div>

        <q-page-sticky position="bottom-right" :offset="[18, 18]">
            <q-btn fab icon="fa fa-plus" color="accent" @click="addBooking">
                <q-tooltip>Add new booking</q-tooltip>
            </q-btn>
          </q-page-sticky>

        <q-dialog :model-value="bookingData !== null" @hide="bookingData=null; bookingObject=null;" no-refocus ref="dialog" v-bind="dialogProps">
            <slot name="bookingForm" v-bind="formAttrs">
                <booking-form v-bind="formAttrs"></booking-form>
            </slot>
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
        overflow: hidden;
        font-size: .8rem;
        height: 1.5rem;
        /*height: 70%;*/
        /*
        top: 50%;
        transform: translate(0, -50%);
        */
    }

    @media (min-width: 700px){
        .booking-dialog{
            min-width: 650px;
       }
    }

    .drag-next, .drag-prev{
        width: 2%;
        height: 100%;
        background-color: #FFFFFF99;
/*        background-color: #FF0000;*/
        z-index: 100;
    }


</style>

<style>
    .q-active-date, .q-calendar-month__day:hover{
        background-color: rgb(199 241 112 / 30%);
    }

    .droppable{
        box-shadow: inset 0 0 0 1px var(--q-accent);
    }

    .q-active-date .q-calendar-month__day--label{
        background-color: var(--sx-dark-black) !important;
        color: white !important;
        border: none !important;
    }

    .q-current-day .q-calendar-month__day--label{
        background-color: var(--sx-blue);
        border-color: var(--sx-blue) !important;
        color: white;
    }

    .q-calendar-month__day--label{
        font-weight: 500;
        color: var(--sx-dark-black);
    }

    .q-calendar-month__head--weekday{
        padding: 0.25rem;
        color: white;
        background-color: var(--sx-black);
        text-transform: uppercase;
        font-size: 0.8rem;
        font-weight: 500;
    }
    
</style>


<script>
    import {ref, computed, toRefs, watch} from "vue";
    import {debounce, date} from "quasar";
    import {QCalendarMonth, today} from '@quasar/quasar-ui-qcalendar/src/index.js';

    // import DialogHeader from "/src/screenx/components/DialogHeader";
    // import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    // import DateTimeInput from "/src/screenx/components/forms/DateTimeInput";
    import draggableDialog from "/src/screenx/composables/draggableDialog";

    import ResourcePlanner from "./ResourcePlanner";
    import {common, day, month, eventColor} from "./composables_booking";
    import calendarUtils from "./composables_calendar";
    import BookingForm from "./DeviceBookingForm";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    // import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        components: {
            QCalendarMonth, ResourcePlanner, BookingForm
            // DateTimeInput, ModelAutocomplete, DialogHeader,
        },
        props: ["bookingForm", "permissions", "initDay", "initEvent", "urlName"],
        setup(props){
            const {bookingForm, permissions, initDay, initEvent, urlName} = toRefs(props);
            
            const calendar = ref(null);
            // const bookingFormEl = ref(null);
            const currentDay = ref(today());
            // const duration = ref(true);
            // const bookingData = ref(null);
            // const bookingObject = ref(null);

            const {
                resources, urlsPromise, goToday, goNext, goPrev
            } = common(calendar, urlName);

            const {
                bookings, getBookings,
            } = month(currentDay, initDay, urlName);
            const {
                // fieldCfg, fieldsCfg, currentResource, deviceOptions, deviceFilter, bookingDevice, deviceError, data: bookingData,
                // confirmBooking, deleteEvent, submitLoading, approve, readonly, modifyEvent,
                // clickTime,
                addBooking, clickTime, modifyEvent,
                bookingData, bookingObject,
                getStyle: dayEventStyle, getEvents: getDayEvents,
                resourceMap, onDrop, onDragStart,
                onDragEnter, onDragOver, onDragEnd, dragging, moveMenu, moveMenuTarget, move, clone, canMove, canClone
            } = day(currentDay, bookingForm, resources, permissions, getBookings, bookings, initEvent, urlName);

            // const fields = fieldsCfg();

            const {
                dayResources, monthLabel, experimentPrefilter, dateLimit, monthResources,
                projectSort, durationTooltip, repTooltip, periodOptions, getDayClass
            } = calendarUtils(currentDay, bookings, resources, resourceMap, dragging, bookingForm);

            if(initDay.value){
                currentDay.value = initDay.value;
            }

            function clickDay({scope}){
                currentDay.value = scope.timestamp.date;
            }

            // function addBooking(){
            //     // bookingDevice.value = [];
            //     // clickTime({
            //     //     scope: {
            //     //         time: "12:00:00",
            //     //     }
            //     // })
            //     const st = new Date(`${currentDay.value} 12:00`).getTime();
            //     bookingData.value = {
            //         booked_from: date.formatDate(st, dfmt),
            //         booked_to: date.formatDate(st + 2 * 60 * 60 * 1000, dfmt),
            //     };

            // }

            // function clickTime({scope}){
            //     const bf = new Date(`${currentDay.value} ${scope.time}`);
            //     bookingData.value = {
            //         resource: scope.resource.id,
            //         booked_from: date.formatDate(bf, dfmt),
            //         booked_to: date.formatDate(bf + 2 * 60 * 60 * 1000, dfmt),
            //     };
            // }

            // function clickTime({scope}){
            //     readonly.value = false;
            //     if(!(permissions.value.book || permissions.value.maintain || permissions.value.request)){
            //         return;
            //     }
            //     // const {date, time} = scope.timestamp;
            //     const booked_from = `${modelValue.value} ${scope.time}`;
            //     const bfd = new Date(booked_from);
            //     const btd = new Date(bfd.getTime() + 2 * 60 * 60 * 1000);

            //     const d = {
            //         booked_from,
            //         // booked_to: DateFormat.asString("yyyy-MM-dd hh:mm", btd),
            //         booked_to: date.formatDate(btd, "YYYY-MM-DD HH:mm"),
            //         user,
            //     }
            //     if(!permissions.value.maintain && !permissions.value.book && permissions.value.request){
            //         d["type"] = "request";
            //     }
            //     data.value = getData(d);
            //     if(scope.resource){
            //         bookingDevice.value = [deviceItem(resMap.value[scope.resource.id])];
            //     }
            //     else{
            //         bookingDevice.value = [];
            //     }
            //     errors.value = getErrors();
            // }

            // function onWheel(evt){
            //     if(evt.deltaY > 0){
            //         goNext();
            //     }
            //     else{
            //         goPrev();
            //     }
            // }

            // const useEndDate = computed(function(){
            //     return !duration.value;
            // });

            // const menuCp = ref(null);

            const dateSelect = ref(null)
            watch(currentDay, function(){
                dateSelect.value.hide();
            });

            const showDragmove = ref(false);
            let showTo = null;
            watch(dragging, function(val){
                if(val){
                    showTo = setTimeout(()=>{
                        showDragmove.value = true;
                        showTo = null;
                    }, 200);
                }
                else{
                    showDragmove.value = false;
                    if(showTo){
                        clearInterval(showTo);
                        showTo = null;
                    }
                }
            });

            // function experimentoptions(opts){
            //     for(const opt of opts){
            //         if(!opt._label && opt.value){
            //             opt._label = opt.label;
            //             opt.label = `${opt.value}: ${opt.label}`;
            //         }
            //     }
            //     return opts;
            // }

            const dialog = ref(null);
            const {dialogProps} = draggableDialog(dialog);

            const formAttrs = ref({
                form: bookingForm, resources, day: currentDay, permissions, data: bookingData,
                booking: bookingObject,
            });

            return {
                // local
                // menuCp,
                // bookingFormEl, experimentPrefilter, duration, useEndDate, dateLimit, projectSort experimentoptions, 
                // fieldCfg, confirmBooking, approve, currentResource, deleteEvent, deviceError,
                // bookingDevice, deviceOptions, deviceFilter, readonly, changeUser: ref(false), submitLoading, periodOptions,
                formAttrs, modifyEvent,
                clickTime, calendar, clickDay, monthLabel, // monthOverview,
                dayResources,
                addBooking,// fields, 
                userId: window.USER.pk, // onWheel: debounce(onWheel, 300, true),
                durationTooltip, repTooltip, dateSelect, showDragmove, dialog, dialogProps,
                dbNext: debounce(goNext, 350, true), dbPrev: debounce(goPrev, 350, true),
                // common
                goToday, goNext, goPrev, resources,
                // day
                currentDay, getDayEvents, bookingData, dayEventStyle,
                onDrop, onDragStart, onDragEnter, onDragOver, onDragEnd, dragging,
                moveMenu, moveMenuTarget, move, clone, canMove, canClone,
                // month
                bookings, monthResources, getDayClass, eventColor
                
            }
        },
    }
</script>
<template>
    <div class="q-pt-md q-px-md q-pb-lg booking-calendar">
        <div class="q-mb-sm grid-gap-025 flex items-center justify-between q-pa-sm bg-sx-light-gray">
            <q-btn color="primary" @click="addBooking">
                <div class="flex items-center grid-gap-05">
                    <q-icon name="fas fa-plus-circle" color="accent"></q-icon>
                    <div>Add booking</div>
                </div>
                <slot name="topLeft"></slot>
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
                <q-btn color="sx-dark-gray" unelevated @click="goNext" icon-right="fa fa-chevron-right">
                    <q-tooltip>Next month</q-tooltip>
                </q-btn>
            </div>
            <div class="flex grid-gap-025">
                <slot name="topRight"></slot>
                <q-btn color="sx-blue" class="text-weight-bold" @click="goToday" label="Today" />
                <q-btn icon="fa fa-bars" flat color="primary">
                    <q-menu>
                        <q-list>
                            <q-item tag="label" v-for="m in userMenu">
                                <q-item-section>
                                    <q-item-label>
                                        {{m.label}}
                                    </q-item-label>
                                </q-item-section>
                                <q-item-section side>
                                    <q-toggle v-model="m.model"></q-toggle>
                                </q-item-section>
                            </q-item>
                            <q-item clickable @click="exportDialog=true">
                                <q-item-section avatar>
                                    <q-icon name="fa fa-download"></q-icon>
                                </q-item-section>
                                <q-item-section>
                                    Export
                                </q-item-section>
                            </q-item>
                        </q-list>
                    </q-menu>
                </q-btn>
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
                    
                    <div :style="{'padding-top': `${(dayPadding(timestamp.date) || 0) * 17 + 4}px`}">
                        <q-chip
                            v-for="{booking, resource, mine, color} in monthDayResources(timestamp)" :key="booking.id"
                            dense class="month-chip text-white" :color="color" v-bind="dragProps(booking, resource, timestamp)"
                            @click="modifyEvent(booking)" clickable :class="{rejected: booking.rejected}"
                        >
                            <q-avatar icon="fa fa-external-link" :class="`text-${contrastColor(color)}`" v-if="booking.external"></q-avatar>
                            <q-avatar icon="fa fa-star" :class="`text-${contrastColor(color)}`" v-else-if="mine"></q-avatar>
                            <slot name="day" v-bind="resourceSlotScope({event: booking, resource})">
                                {{resource.label}}<span class="q-ml-xs" v-if="!booking.whole_day">{{durationTooltip(booking)}}</span>
                            </slot>
                        </q-chip>
                    </div>
                    
                </template>

                <template #week="{scope: {week, weekdays}}">
                    <div class="position-relative">
                        <q-chip
                            dense class="week-chip absolute" text-color="white" :style="style"
                            v-bind="{...props, ...dragProps(booking, resource, week[0].date)}"
                            v-for="{style, props, booking, resource, mine, color} in monthWeekResources(week, weekdays)"
                            :key="`${week[0].date}-${booking.id}`" :class="{rejected: booking.rejected}"
                            @click="modifyEvent(booking)" clickable
                        >
                            <q-avatar icon="fa fa-external-link" :class="`text-${contrastColor(color)}`" v-if="booking.external"></q-avatar>
                            <q-avatar icon="fa fa-star" :class="`text-${contrastColor(color)}`" v-else-if="mine"></q-avatar>
                            <slot name="day" v-bind="resourceSlotScope({event: booking, resource})">
                                {{resource.label}} <span v-if="!booking.whole_day">{{durationTooltip(booking)}}</span>
                            </slot>
                        </q-chip>
                    </div>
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
            <div class="q-mt-sm q-pa-sm bg-sx-light-gray">
                <resource-planner :resources="dayResources" :date="new Date(currentDay).toDateString()" @click-time="clickTime" class="bg-sx-white">
                     <template #resource-intervals="scope">
                            <template
                              v-for="(event, index) in getDayEvents(scope)"
                              :key="index"
                            >
                                <q-chip
                                    :color="event.color" text-color="white" style="margin: 0;"
                                    class="resource-chip"
                                    :style="{...dayEventStyle(event), ...event.style}" @click="modifyEvent(event.event)"
                                    v-bind="event.attrs" :class="{rejected: event.event.rejected}"
                                    :clickable="event.event.type != 'groupSpan'"
                                >
                                    <q-avatar v-if="event.event.external"
                                        icon="fa fa-external-link" :class="`text-${contrastColor(event.color)}`"
                                        class="q-mr-none"
                                    />
                                    <q-avatar
                                        icon="fa fa-star" :class="`text-${contrastColor(event.color)}`"
                                        class="q-mr-none" v-else-if="event.event.user == userId"
                                    />
                                    <slot name="resource" v-bind="resourceSlotScope(event)">
                                        {{event.event.username}}: {{event.event.label}}
                                    </slot>
                                </q-chip>
                            </template>
                        </template>

                        <template #resource-intervals-narrow="scope">
                            <template
                              v-for="(event, index) in getDayEvents(scope)"
                              :key="index"
                            >
                                <q-chip
                                    :color="event.color" text-color="white"
                                    @click="modifyEvent(event.event)"
                                    v-bind="event.attrs" clickable
                                    v-if="event.event.type != 'groupSpan'"
                                >
                                    <q-avatar icon="fa fa-star" :class="`text-${contrastColor(event.color)}`" class="q-mr-none" v-if="event.event.user == userId"></q-avatar>
                                    <slot name="resourceNarrow" v-bind="resourceSlotScope(event)">
                                        {{event.event.username}}: {{event.event.label}} {{durationTooltip(event.event)}}
                                    </slot>
                                </q-chip>
                            </template>
                        </template>
                </resource-planner>
            </div>
        </div>

        <!-- <q-page-sticky position="bottom-right" :offset="[18, 18]">
            <q-btn class="addFloat" fab icon="fa fa-plus" color="accent" @click="addBooking">
                <q-tooltip>Add new booking</q-tooltip>
            </q-btn>
          </q-page-sticky> -->

        <q-dialog
            :model-value="bookingData !== null && (resources.length > 0 || resources === false)" persistent
            @hide="bookingData=null; bookingObject=null;" no-refocus ref="dialog" v-bind="dialogProps"
            :allow-focus-outside="focusOutside"
        >
            <slot name="bookingForm" v-bind="formAttrs">
                <!-- <booking-form v-bind="formAttrs"></booking-form> -->
            </slot>
        </q-dialog>

        <q-dialog v-model="exportDialog" full-height full-width persistent>
            <q-card>
                <dialog-header>
                    Export calendar data
                    <template #right>
                        <q-btn flat icon="fa fa-download" @click="exportCsv">
                            <q-tooltip>Download to .csv</q-tooltip>
                        </q-btn>
                    </template>
                </dialog-header>
                <q-card-section>
                    <booking-export
                        :export-exclude="exportExclude" :form="exportForm" :urlName="urlName" ref="exportRef"
                        :resources="resources" :resource-name="resourceName" :export-extra-columns="exportExtraColumns"
                    />
                            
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

    .week-chip{
        font-size: 0.7em;
        margin: 0px;
        overflow: hidden;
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

 /*   .addFloat{
        opacity: 50%;
        transition: opacity 0.5s;
    }

    .addFloat:hover{
        opacity: 100%;   
    }*/

    .rejected{
        opacity: 0.5;
    }


</style>

<style>
    .q-calendar-month__week--events{
        overflow: visible !important;
    }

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
    import {ref, toRefs, watch, inject} from "vue";
    import {debounce, colors, Cookies} from "quasar";
    import axios from "axios";
    import {QCalendarMonth, today} from '@quasar/quasar-ui-qcalendar/src/index.js';

    import draggableDialog from "@screenx/core/composables/draggableDialog";
    import {contrast} from "@screenx/core/utils_colors";
    import {urls, getDefault} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";

    import ResourcePlanner from "./ResourcePlanner";
    import {common, day, month, eventColor} from "./composables_booking";
    import calendarUtils from "./composables_calendar";
    import BookingExport from "./BookingExport";

    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    export default {
        components: {
            QCalendarMonth, ResourcePlanner, DialogHeader, BookingExport // BookingForm
        },
        props: {

            bookingForm: Object,
            permissions: Object,
            initDay: String,
            initEvent: Number,
            urlName: String,
            exportForm: Object,
            bookingTypes: Object,
            rejected: Boolean,
            settingsKey: String,
            settings: Object,
            filter: Function,
            bookingColor: Function,
            exportExclude: Array,
            resourceName: String,
            exportExtraColumns: Array,
            focusOutside: {
                type: Boolean,
                default: false,
            },
            mineFilter: {
                type: Object,
                default(){
                    return {
                        init: false,
                        filter(booking, user){
                            return booking.user == user.pk;
                        }
                    }
                }
            }
        },
        emits: ["resources"],
        setup(props, {emit}){
            const {
                bookingForm, permissions, initDay, initEvent, urlName, bookingTypes,
                rejected, settingsKey, settings, filter, bookingColor, mineFilter
            } = toRefs(props);
            const showRejected = ref(rejected.value !== undefined ? Boolean(rejected.value) : getDefault(settings.value, "showRejected", false));
            const autoRefresh = ref(getDefault(settings.value, "autoRefresh", true));
            const calendar = ref(null);
            const currentDay = ref(initDay.value || today());
            const user = inject("user");
            const showMine = ref(mineFilter.value.init);

            const {
                resources, goToday, goNext, goPrev
            } = common(calendar, urlName, emit);

            const {
                bookings, bookingsWeek, getBookings, // dayPadding
            } = month(currentDay, initDay, urlName, autoRefresh);

            function _filter(booking){
                if(booking.rejected && !showRejected.value){
                    return false;
                }
                if(filter.value && !filter.value(booking)){
                    return false;
                }
                if(showMine.value){
                    return mineFilter.value.filter(booking, user);
                }
                return true;
            }

            function _bookingColor(booking){
                let color;
                if(bookingColor.value){
                    color = bookingColor.value(booking)
                }
                if(!color){
                    color = booking.color;
                }
                if(!color){
                    color = bookingTypes.value[booking.type].color;
                }
                return color || "primary";
            }

            const {
                addBooking, clickTime, modifyEvent,
                bookingData, bookingObject,
                getStyle: dayEventStyle, getEvents: getDayEvents,
                resourceMap, onDrop, onDragStart,
                onDragEnter, onDragOver, onDragEnd, dragging, moveMenu, moveMenuTarget, move, clone, canMove, canClone
            } = day(currentDay, bookingForm, resources, permissions, getBookings, bookings, initEvent, urlName, _bookingColor, _filter);

            // const fields = fieldsCfg();

            const {
                dayResources, monthLabel, monthDayResources, monthWeekResources,
                durationTooltip, repTooltip, getDayClass, dayPadding,
            } = calendarUtils(currentDay, bookings, bookingsWeek, resources, resourceMap, dragging, bookingForm, _bookingColor, _filter);

            // if(initDay.value){
            //     currentDay.value = initDay.value;
            // }

            function clickDay({scope}){
                currentDay.value = scope.timestamp.date;
            }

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

            const dialog = ref(null);
            const {dialogProps} = draggableDialog(dialog);

            const formAttrs = ref({
                resources,
                form: bookingForm,
                day: currentDay, permissions, data: bookingData,
                booking: bookingObject, urlName,
                onRefresh(){
                    getBookings(currentDay, true, true);
                    bookingData.value = null;
                },
                bookingTypes: bookingTypes.value,
            });

            function resourceSlotScope(event){
                return {
                    event: event.event,
                    resource: event.resource,
                    resourceMap: resourceMap.value,
                    durationLabel: durationTooltip,
                    repetitionLabel: repTooltip,
                    bookingTypes: bookingTypes.value,
                }
            }

            function dragProps(booking, resource, timestamp){
                return {
                    draggable: booking.user == user.pk || permissions.value.modify_others ? 'true' : 'false',
                    onDragstart(event){
                        onDragStart(event, booking, resource, timestamp)
                    },
                    onDragend(event){
                        onDragEnd(event);
                    }

                }
            }

            const accentColor = colors.getPaletteColor('accent');

            const contrastCache = new Map();
            const colorTry = ['primary', 'secondary', 'accent', 'positive', 'negative', 'info', 'warning', 'white'];
            function contrastColor(color){
                if(contrastCache.has(color)){
                    return contrastCache.get(color);
                }
                const color2contrast = new Map();
                const pc = colors.getPaletteColor(color);
                for(const c of colorTry){
                    color2contrast.set(c, contrast(pc, colors.getPaletteColor(c)));
                }
                const ra = Array.from(color2contrast);
                ra.sort((a, b)=>b[1] - a[1]);
                const res = ra[0][0];
                contrastCache.set(color, res);
                return res;
            }

            async function saveSettings(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("settings", JSON.stringify({
                    showRejected: showRejected.value,
                    autoRefresh: autoRefresh.value,
                }));
                fd.set("key", settingsKey.value);
                axios.post(await urls("settings"), fd);
            }

            watch([showRejected, autoRefresh], function(){
                saveSettings();
            });

            const exportRef = ref(null);
            const exportDialog = ref(false);
            function exportCsv(){
                exportRef.value.toCsv();
            }

            const {addFab} = inject("fab");
            addFab("booking-add", ref({
                show: true,
                props: {
                    icon: "fa fa-plus",
                    color: "accent",
                    onClick(){
                        addBooking()
                    },
                    class: "fab-transparent"
                },
                tooltip: "Add new booking",
            }));

          //   <!-- <q-page-sticky position="bottom-right" :offset="[18, 18]">
          //   <q-btn class="addFloat" fab icon="fa fa-plus" color="accent" @click="addBooking">
          //       <q-tooltip>Add new booking</q-tooltip>
          //   </q-btn>
          // </q-page-sticky> -->

            return {
                // local
                formAttrs, modifyEvent,
                clickTime, calendar, clickDay, monthLabel, // monthOverview,
                dayResources, resourceSlotScope, contrastColor,
                addBooking,// fields, 
                userId: user?.pk, // onWheel: debounce(onWheel, 300, true),
                durationTooltip, repTooltip,
                userMenu: ref([
                    {label: "Show only mine", model: showMine},
                    {label: "Show rejected", model: showRejected},
                    {label: "Auto refresh", model: autoRefresh},
                ]),
                dateSelect, showDragmove, dialog, dialogProps,
                dbNext: debounce(goNext, 350, true), dbPrev: debounce(goPrev, 350, true),
                // common
                goToday, goNext, goPrev, resources,
                // day
                currentDay, getDayEvents, bookingData, dayEventStyle,
                onDrop, onDragEnter, onDragOver, dragging, dragProps, // onDragStart, onDragEnd,
                moveMenu, moveMenuTarget, move, clone, canMove, canClone,
                // month
                monthDayResources, getDayClass, eventColor, monthWeekResources, dayPadding,
                exportDialog, exportCsv, exportRef,
                
            }
        },
    }
</script>
<template>
    <div class="q-pt-sm">
        <div class="q-mx-sm q-mb-sm q-gutter-sm flex items-center">
            <q-btn label="< Back" @click="selectedDay=null" v-if="selectedDay !== null" />
            <q-btn @click="goToday" label="Today" />
            <q-btn @click="goPrev" label="< Prev" />
            <q-btn @click="goNext" label="Next >" />
            <span v-if="selectedDay" class="text-h6 q-ml-lg">{{new Date(selectedDay).toDateString()}}</span>
            <span v-else class="text-h6">{{monthLabel}}</span>
        </div>
        <q-calendar-resource
            v-if="selectedDay"
            v-model="selectedDay"
            v-model:model-resources="devices"
            resource-key="id" resource-label="label" ref="calendar"
            hour24-format :interval-minutes="60"
            :cell-width="80" bordered @click-time="clickTime"
            hoverable animated :resource-min-height="40"
        >
            <template #resource-intervals="{scope}">
                <template
                  v-for="(event, index) in getEvents(scope)"
                  :key="index"
                >
                    <q-chip
                        color="primary" square text-color="white" style="margin: 0;"
                        :label="`${event.username}: ${event.label}`"
                        :style="getStyle(event)" clickable @click="modifyEvent(event)"
                        v-bind="event.attrs"
                    />
                </template>
            </template>
        </q-calendar-resource>
        <q-calendar-month
            v-else :weekdays="[1,2,3,4,5,6,0]"
            bordered ref="calendar" v-model="monthVal"
            @click-day="clickDay" animated
        ></q-calendar-month>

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
    import {ref, watch, computed, toRefs} from "vue";
    import {QCalendarMonth, QCalendarResource, today} from '@quasar/quasar-ui-qcalendar/src/index.js';
    import axios from "axios";
    import {form} from "@maddogcz/djangoforms";
    import {Cookies, Notify} from "quasar";

    import DialogHeader from "/src/components/DialogHeader";
    import {hasKey, urls} from "/src/utils";


    import '@quasar/quasar-ui-qcalendar/src/QCalendarVariables.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarTransitions.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarMonth.sass'
    import '@quasar/quasar-ui-qcalendar/src/QCalendarResource.sass'
    export default {
        components: {
            QCalendarMonth, QCalendarResource, DialogHeader
        },
        props: ["bookingForm"],
        setup(props){
            const {bookingForm} = toRefs(props);
            const {data: bookingData, errors: bookingErrors, fieldCfg, getData, getErrors} = form(bookingForm);
            bookingData.value = null;

            const calendar = ref(null), selectedDay = ref(null);
            const monthVal = ref(today())/*, bookTime = ref(null)*/;
            const events = ref([]);
            const bookingFormEl = ref(null);
            // bookDetails = ref(null),
            const actionUrl = ref(""), actionIdUrl = ref(""), devices = ref([]);
            const urlsPromise = urls(["booking:actions", ["booking:actions", ["0000"]], "booking:devices"]).then(([u, uid, dvcs])=>{
                actionUrl.value = u;
                actionIdUrl.value = uid;
                axios.get(dvcs).then(({data})=>{
                    devices.value = data.devices;
                });
            });

            function goToday(){
                calendar.value.moveToToday();
            }

            function goNext(){
                calendar.value.next();
            }

            function goPrev(){
                calendar.value.prev();
            }

            function clickDay({scope}){
                selectedDay.value = scope.timestamp.date;
            }

            async function getBookings(day=null){
                day = day === null ? selectedDay.value : day;
                const res = await axios.get(actionUrl.value, {
                    params: {
                        day,
                    }
                });

                events.value = res.data.bookings;
            }

            watch(selectedDay, function(val){
                if(val){
                    getBookings(val);
                }
                else{
                    events.value = [];
                }
            }); 

            function clickTime({scope}){
                // bookTime.value = scope;
                bookingData.value = getData({
                    device: scope.resource.id,
                    date: scope.timestamp.date,
                    start: scope.timestamp.time,
                });
                bookingErrors.value = getErrors();
            }

            function handleResponse(resp){
                if(resp.message){
                    Notify.create({
                        message: resp.message,
                        type: resp.status ? "positive": "negative",
                    })
                }
                if(resp.form && resp.form.errors && Object.keys(resp.form.errors).length){
                    bookingErrors.value = getErrors(resp.form.errors);
                }
                if(resp.status){
                    bookingData.value = null;
                }
                getBookings();
            }

            async function confirmBooking(){
                const fd = new FormData(bookingFormEl.value);
                let resp;
                const bid = bookingData.value.id;
                if(bid){
                    resp = await axios.put(actionIdUrl.value.replace("0000", bid), fd, {
                        headers: {
                            "X-CSRFToken": Cookies.get("csrftoken"),
                        }
                    });
                }

                else{
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    resp = await axios.post(actionUrl.value, fd);

                }
                await resp;
                const data = resp.data;
                handleResponse(data);
            }

            function getStyle(event){
                return {
                    position: 'absolute',
                    background: 'white',
                    left: `${event.left}px`,
                    width: `${event.width}px`,
                }
            }

            function parseTime(t){
                const [, h, m] = t.match(/(\d+):(\d+)/);
                return [parseInt(h), parseInt(m)];
            }

            function getEvents(scope){
                const res = [];
                const resId = scope.resource.id;
                const resourceEvents = events.value[resId];
                if(resourceEvents && resourceEvents.length){
                    const date = new Date(selectedDay.value);
                    for(const evt of resourceEvents){
                        const evtDate = new Date(evt.date);
                        let start = evt.start;
                        let duration = evt.duration;
                        const attrs = {};
                        if(evtDate < date){ // if event start previous day (s)
                            attrs.icon = "fa fa-angle-left";
                            const [sh, sm] = parseTime(start);
                            start = "00:00";
                            const endDate = new Date( // compute end timestamp
                                evtDate.getTime() + ((sh + duration) * 60 + sm) * 60 * 1000
                            );
                            // recompute duration starting this day
                            duration = (endDate - date) / (1000 * 60 * 60);
                        }

                        // compute max duration - starting event start time, ends by end of this day
                        const [h, m] = parseTime(start);
                        const maxDuration = 24 - (parseInt(h) + parseInt(m) / 60);
                        if(duration > maxDuration){
                            attrs["icon-right"] = "fa fa-angle-right";
                        }
                        res.push({
                            left: scope.timeStartPosX(start),
                            width: scope.timeDurationWidth(Math.min(maxDuration, duration) * 60),
                            label: evt.label,
                            username: evt.username,
                            event: evt,
                            resource: resId,
                            attrs
                        });
                    }
                }
                return res
            }

            function modifyEvent(event){
                bookingData.value = getData({
                    device: event.resource,
                    date: selectedDay.value,
                    ...event.event,
                });
                bookingErrors.value = getErrors();
            }

            async function deleteEvent(id){
                const resp = await axios.delete(actionIdUrl.value.replace("0000", id), {
                    headers: {
                        "X-CSRFToken": Cookies.get("csrftoken"),
                    }
                });
                handleResponse(resp.data);
            }

            const resMap = computed(function(){
                const res = {};
                for(const d of devices.value){
                    res[d.id] = d;
                }
                return res;
            });

            const currentResource = computed(function(){
                const did = bookingData.value.device;
                return resMap.value[did].label;
            });

            const monthLabel = computed(function(){
                const d = new Date(monthVal.value);
                return `${d.toLocaleString('default', {month: 'long'})} ${d.getFullYear()}`;
            });

            return {
                selectedDay, monthVal, goToday, goNext, goPrev, clickDay, clickTime, devices, /*bookTime,*/ calendar,
                monthLabel, events, getEvents, confirmBooking, getStyle, fieldCfg, bookingData, bookingForm, bookingFormEl,
                currentResource, modifyEvent, deleteEvent
            }
        }
    }
</script>
import {watch, ref, computed} from "vue";
import {Notify, Cookies} from "quasar";
import axios from "axios";
import DateFormat from "date-format";

import {today} from '@quasar/quasar-ui-qcalendar/src/index.js';
import {form} from "@maddogcz/djangoforms";

import {urls} from "/src/utils";


export function common(calendar){
    // const actionUrl = ref(""), actionIdUrl = ref(""),
    const devices = ref([]);
    const dayEvents = ref([]);
    
    const selectedDay = ref(null);

    urls("booking:devices").then(url=>{
        axios.get(url).then(({data})=>{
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

    return {
        devices, goToday, goNext, goPrev
    }
}

export function month(){
    const modelValue = ref(today());
    const events = ref({});

    const actionUrl = ref("");

    urls("booking:actions").then(url=>{
        actionUrl.value = url;
        getBookings();
    });
    
    async function getBookings(month=null){
        month = month === null ? today() : modelValue.value;
        const res = await axios.get(actionUrl.value, {
            params: {
                month,
            }
        });

        events.value = res.data.bookings;

    }

    watch(modelValue, getBookings);

    return {
        modelValue, events, getBookings
    }

}

export function day(bookingForm, devices, permissions, bookingFormEl){
    const modelValue = ref(null);
    const events = ref([]);

    const {data, errors, fieldCfg, getData, getErrors} = form(bookingForm);
    const user = data.value.user;
    data.value = null;

    const actionUrl = ref(""), actionIdUrl = ref("");

    urls(["booking:actions", ["booking:actions", ["0000"]]]).then(([u, uid])=>{
        actionUrl.value = u;
        actionIdUrl.value = uid;
    });

    async function getBookings(day=null){
        day = day === null ? modelValue.value : day;
        const res = await axios.get(actionUrl.value, {
            params: {
                day,
            }
        });

        events.value = res.data.bookings;
    }

    watch(modelValue, function(val){
        if(val){
            getBookings(val);
        }
        else{
            events.value = [];
        }
    });

    function clickTime({scope}){
        if(!permissions.value.book){
            return;
        }
        const {date, time} = scope.timestamp;
        const booked_from = `${date} ${time}`;
        const bfd = new Date(booked_from);
        const btd = new Date(bfd.getTime() + 2 * 60 * 60 * 1000);

        data.value = getData({
            device: scope.resource.id,
            booked_from,
            booked_to: DateFormat.asString("yyyy-MM-dd hh:mm", btd),
            user,
        });
        errors.value = getErrors();
    }

    function handleResponse(resp){
        if(resp.message){
            Notify.create({
                message: resp.message,
                type: resp.status ? "positive": "negative",
            })
        }
        if(resp.form && resp.form.errors && Object.keys(resp.form.errors).length){
            errors.value = getErrors(resp.form.errors);
        }
        if(resp.status){
            data.value = null;
        }
        getBookings();
    }

    async function confirmBooking(){
        const fd = new FormData(bookingFormEl.value);
        let resp;
        const bid = data.value.id;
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
        handleResponse(resp.data);
    }

    function getStyle(event){
        return {
            position: 'absolute',
            background: 'white',
            left: `${event.left}px`,
            width: `${event.width}px`,
            top: '6px',
        }
    }

    function eventColor(event){
        if(event.event.type == "failure"){
            return "negative";
        }
        if(event.event.type == "maintenance"){
            return "positive";
        }
        return "primary";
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
            const date = new Date(modelValue.value);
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
        const evt = event.event;

        if(evt.userid != permissions.value.user_id && !permissions.value.modify_others){
            return;
        }
        if(evt.type != "booking" && !permissions.value.administrate){
            return;
        }
        const {date, start, duration} = evt;
        const booked_from = `${date} ${start}`;
        const bfd = new Date(booked_from);
        const btd = new Date(bfd.getTime() + duration * 60 * 60 * 1000);
        data.value = getData({
            device: event.resource,
            booked_from,
            booked_to: DateFormat.asString("yyyy-MM-dd hh:mm", btd),
            ...evt,
        });
        errors.value = getErrors();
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
        const did = data.value.device;
        return resMap.value[did].label;
    });

    return {
        modelValue, events, getBookings, data, fieldCfg, clickTime, getStyle, getEvents, modifyEvent, deleteEvent, confirmBooking,
        currentResource, eventColor,
    }
}
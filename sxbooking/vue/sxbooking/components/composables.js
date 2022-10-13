import {watch, ref, computed} from "vue";
import {Notify, Cookies, Dialog} from "quasar";
import axios from "axios";
import DateFormat from "date-format";

import {today} from '@quasar/quasar-ui-qcalendar/src/index.js';
import {form} from "@maddogcz/djangoforms";

import {urls, hasKey} from "/src/utils";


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
    let currentEdit;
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

        const d = {
            booked_from,
            booked_to: DateFormat.asString("yyyy-MM-dd hh:mm", btd),
            user,
        }
        d[scope.resource.type] = scope.resource.pk; // device or group
        data.value = getData(d);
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
            const errs = resp.form.errors;
            errors.value = getErrors(errs);
            if(hasKey(errs, "__all__")){
                for(const message of errs["__all__"]){
                    Notify.create({
                        type: "negative",
                        message,
                    });
                }
            }
        }

        if(resp.status){
            data.value = null;
        }
        getBookings();
    }


    async function _confirmBooking(repeating=null){
        const fd = new FormData(bookingFormEl.value);
        if(repeating){
            fd.set("repeating", repeating);
        }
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

    function confirmRepating(title, all=true){
        const items = [
            {label: "Only this booking", value: "this"},
            {label: "This and following bookings", value: "follow"},
        ]
        if(all){
            items.push(
                {label: "All bookings", value: "all"},
            );
        }
        return new Promise((resolve)=>{
            Dialog.create({
                title: `${title} repeating booking`,
                options: {
                    type: "radio",
                    model: "this",
                    items,
                },
                cancel: true,
                persistent: true,
            }).onOk(data=>{
                resolve(data);
            }).onCancel(()=>{
                resolve(null);
            });
        })
    }

    async function confirmBooking(){
        if(data.value.id && data.value.repeat){
            const {date, start, duration, period: cPeriod, repetitions: cRep} = currentEdit.event;
            const fr = `${date} ${start}`;
            const toDate = new Date(new Date(fr).getTime() + duration * 60 * 60 * 1000);
            let timeChange = false;
            const {booked_from, booked_to, period, repetitions} = data.value;
            if(fr != booked_from || toDate.getTime() != new Date(booked_to).getTime() || period != cPeriod || repetitions != cRep){
                timeChange = true;
            }

            const cf = await confirmRepating("Modify", !timeChange);
            if(cf){
                _confirmBooking(cf);
            }
        }
        else{
            _confirmBooking();
        }
        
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
        if(event.event.type == "groupSpan"){
            return "secondary";
        }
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

    function processEvent(evt, date, scope){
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
        return {
            left: scope.timeStartPosX(start),
            width: scope.timeDurationWidth(Math.min(maxDuration, duration) * 60),
            // label: evt.label,
            // username: evt.username,
            // event: evt,
            // resource: resId,
            attrs
        };
        // res.push();
    }

    function getEvents(scope){
        const res = [];
        const resId = scope.resource.id;
        const resourceEvents = events.value[resId];
        // let groupEvents = [];
        if(scope.resource.group){
            // const group = resMap.value[scope.resource.group];
            const groupEvents = events.value[scope.resource.group] || [];
            const date = new Date(modelValue.value);
            for(const ge of groupEvents){
                res.push({
                    event: {
                        type: "groupSpan",
                    },
                    ...processEvent(ge, date, scope),
                });
            }
            console.log(groupEvents);
        }
        if(resourceEvents && resourceEvents.length){
            const date = new Date(modelValue.value);
            for(const evt of resourceEvents){
                res.push({
                    label: evt.label,
                    username: evt.username,
                    event: evt,
                    resource: resId,
                    ...processEvent(evt, date, scope)
                });
            }
        }
        return res
    }

    function modifyEvent(event){
        const evt = event.event;
        currentEdit = event;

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
        const d = {
            repeat: Boolean(evt.period),
            // device: event.resource,
            booked_from,
            booked_to: DateFormat.asString("yyyy-MM-dd hh:mm", btd),
            user: evt.userid,
            ...evt,
        };
        const resource = resMap.value[event.resource];
        d[resource.type] = resource.pk; // device or group
        
        data.value = getData(d);
        errors.value = getErrors();
    }

    async function _deleteEvent(id, repeating=null){
        const resp = await axios.delete(actionIdUrl.value.replace("0000", id), {
            headers: {
                "X-CSRFToken": Cookies.get("csrftoken"),
            },
            data: repeating === null ? null : {
                repeating,
            }
        });
        handleResponse(resp.data);
    }

    async function deleteEvent(id){
        if(data.value.repeat){
            const cf = await confirmRepating("Delete");
            if(cf){
                _deleteEvent(id, cf);
            }
        }
        else{
            _deleteEvent(id);
        }
    }

    const resMap = computed(function(){
        const res = {};
        for(const d of devices.value){
            res[d.id] = d;
            if(d.children){
                for(const ch of d.children){
                    res[ch.id] = ch;
                }
            }
        }
        return res;
    });

    const currentResource = computed(function(){
        const did = data.value.device ? `device-${data.value.device}` : `group-${data.value.group}`;
        return resMap.value[did].label;
    });

    return {
        modelValue, events, getBookings, data, fieldCfg, clickTime, getStyle, getEvents, modifyEvent, deleteEvent, confirmBooking,
        currentResource, eventColor,
    }
}
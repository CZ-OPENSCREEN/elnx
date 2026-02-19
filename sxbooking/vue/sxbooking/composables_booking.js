import {watch, ref, computed, onMounted, onUnmounted} from "vue";
import {Notify, date} from "quasar";
import axios from "axios";
// import DateFormat from "date-format";

// import {today} from '@quasar/quasar-ui-qcalendar/src/index.js';
import {today} from '@quasar/quasar-ui-qcalendar'

import {urls, hasKey} from "@screenx/core/utils.js";

export const dfmt = "YYYY-MM-DD HH:mm";
export const ddfmt = "YYYY-MM-DD";

function timestamp2date(ts){
    const [year, month, day] = ts.split("-").map(x=>parseInt(x));
    return new Date(year, month - 1, day);
}


export function getStackMap(events){
    const smap = new Map([[0, []]]);
    const res = {};
    function getStartEnd(evt){
        let start, end;
        if(evt.whole_day){
            start = new Date(`${evt.date} 00:00`);
            end = date.addToDate(new Date(`${evt.end} 00:00`), {days: 1});
        }
        else{
            start = evt.date, end = evt.end;
        }

        return [start, end];
    }

    for(const evt of events){
        let placed = false;
        let stack;
        for(const [st, evts] of smap){
            let clash = false
            for(const pevt of evts){
                const [start,] = getStartEnd(evt);
                const [,pend] = getStartEnd(pevt);
                if(pend > start){
                    clash = true;
                    break;
                }
            }
            if(!clash){
                evts.push(evt);
                stack = st;
                placed = true;
                res[evt.id] = stack;
                break;
            }
        }
        if(!placed){
            stack = Math.max(...smap.keys()) + 1;
            smap.set(stack, [evt]);
            res[evt.id] = stack;
        }
    }
    return res;

}


export function getMonday(d){
    return date.subtractFromDate(d, {days: date.getDayOfWeek(d) - 1});
}


export function getWeeks(month){
    const fdom = date.adjustDate(new Date(`${month} 00:00`), {day: 1});
    const monthNum = fdom.getMonth();
    // const dow = date.getDayOfWeek(fdom);
    const monday = getMonday(fdom);
    const weeks = [monday];
    for(;;){
        const nextMonday = date.addToDate(weeks[weeks.length - 1], {days: 7});
        weeks.push(nextMonday);
        if(nextMonday.getMonth() != monthNum){
            break;
        }
    }
    return weeks;
}


export function common(calendar, urlName, emit){
    const resources = ref([]);
    // const dayEvents = ref([]);

    urls(`${urlName.value}-resources`).then(url=>{
        axios.get(url).then(({data})=>{
            resources.value = data.resources;
            emit("resources", resources.value);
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
        resources, goToday, goNext, goPrev
    }
}

export function eventColor(event){
    switch(event.event.type){
        case "groupSpan":
            return "secondary";
        case "failure":
            return "negative";
        case "maintenance":
            return "positive";
        case "request":
            return "info";
        default:
            return "primary";
    }
}

export function month(modelValue, initDay, urlName, autoRefresh){
    const bookings = ref({});
    const actionUrl = ref("");
    const bookingsWeek = ref({});
    // const dayPadding = ref({});

    const urlPromise = urls(`${urlName.value}-actions`).then(url=>{
        actionUrl.value = url;
        getBookings(initDay.value);
    });
    
    let lastRefresh, lastBooking, lastUpdate;
    async function getBookings(month=null, forceCheck=false, forceUpdate=false){
        await urlPromise;
        // dayPadding.value = {};
        month = month === null ? today() : modelValue.value;
        const cdate = timestamp2date(month);
        let monthCahnged = true;
        if(lastBooking){
            if(lastBooking.getMonth() == cdate.getMonth() && lastBooking.getYear() == cdate.getYear()){
                monthCahnged = false;
            }
        }
        if(!monthCahnged && !forceCheck){
            return;
        }
        // const _lastBooking = lastBooking;
        lastBooking = new Date(month);
        lastRefresh = new Date();
        const resp = (await axios.get(actionUrl.value, {
            params: {
                month,
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                // use update only if month didn't change or force refresh is ON
                update: lastUpdate && !monthCahnged && !forceUpdate ? lastUpdate.toISOString() : null,
                session_expiry_check: 1, // prevent regular update check to renew the login session
            }
        })).data;
        if(resp.bookings === null){ // no change
            return;
        }
        lastUpdate = new Date(resp.date);
        const res = resp.bookings;
        const weeks = getWeeks(month);
        // const fdom = date.adjustDate(new Date(`${month} 00:00`), {day: 1});
        // const monthNum = fdom.getMonth();
        // const dow = date.getDayOfWeek(fdom);
        // const monday = date.subtractFromDate(fdom, {days: dow - 1});
        // const weeks = [monday];
        // for(;;){
        //     const nextMonday = date.addToDate(weeks[weeks.length - 1], {days: 7});
        //     weeks.push(nextMonday);
        //     if(nextMonday.getMonth() > monthNum){
        //         break;
        //     }
        // }

        const bid2days = {};
        const days = Object.keys(res);
        days.sort();
        for(const day of days){
            const resources = res[day];
            for(const rid of Object.keys(resources)){
                const rbookings = resources[rid];
                for(const rb of rbookings){
                    if(!hasKey(bid2days, rb.id)){
                        bid2days[rb.id] = [];
                    }
                    bid2days[rb.id].push(day);
                }
            }
        }

        function getDayMs(d){
            const ds = date.startOfDate(d, "days");
            return d.getTime() - ds.getTime();
        }

        bookingsWeek.value = {};
        const multidayProcessed = new Set();
        for(const day of Object.keys(res)){
            const resources = res[day];
            for(const rid of Object.keys(resources)){
                const rbookings = resources[rid];
                for(const rb of rbookings){
                    if(!rb.whole_day){
                        const start = new Date(rb.date);
                        rb.date = start
                        rb.end = new Date(rb.end);
                    }

                    if(multidayProcessed.has(rb.id)){
                        continue;
                    }
                    const days = bid2days[rb.id];
                    if(days.length > 1 || rb.whole_day){
                        const start = new Date(`${days[0]} 00:00`);
                        const end = new Date(`${days[days.length - 1]} 00:00`);
                        // console.log(start, end);
                        // for(const day of days){
                        //     // if(!hasKey(dayPadding.value, day)){
                        //     //     dayPadding.value[day] = 0;
                        //     // }
                        //     // dayPadding.value[day]++;
                        // }

                        for(let wi = 0; wi < weeks.length - 1; wi++){
                            const week = weeks[wi];
                            const weekEnd = weeks[wi + 1];
                            // console.log(week, weekEnd, end);
                             // || date.isSameDate(start, weekEnd)
                            if(start < weekEnd && (end > week || date.isSameDate(end, week))){
                                let next;
                                if(rb.whole_day){
                                    next = end >= weekEnd;
                                }
                                else{
                                    next = rb.end > weekEnd;
                                }
                                const prev = start < week;  // , next = end >= weekEnd;
                                let startDay = prev ? 1 : start.getDay(), endDay = next ? 7 : end.getDay();
                                // console.log(rb, end, weekEnd);
                                if(startDay == 0){
                                    startDay = 7; // shift Sunday to the end
                                }
                                if(endDay == 0){
                                    endDay = 7; // shift Sunday to the end
                                }

                                // WHOLE DAY 2 TIME CONVERSION
                                let res;
                                if(rb.whole_day){
                                    res = {
                                        prev, next,
                                        booking: rb,
                                        start: (startDay - 1) / 7,
                                        duration: ((endDay - startDay) + 1) / 7,
                                    };
                                }
                                else{
                                    const dayPerc = 1 / 7;
                                    const dayMs = 24 * 60 * 60 * 1000;
                                    const startPerc = prev ? 0 : (startDay - 1) * dayPerc + (getDayMs(rb.date) / dayMs) * dayPerc;

                                    // handle edge case when event ends at midnight on week-break
                                    const pseudoNext = date.isSameDate(rb.end, weekEnd)
                                    if(rb.id == 13){console.log() };
                                    res = {
                                        prev, next,
                                        booking: rb,
                                        start: startPerc,
                                        duration: ((next  ? weekEnd : rb.end) - (prev ? week : rb.date)) / (weekEnd - week),
                                    };
                                }

                                multidayProcessed.add(rb.id);
                                const dkey = date.formatDate(week, ddfmt);
                                if(!hasKey(bookingsWeek.value, dkey)){
                                    bookingsWeek.value[dkey] = [];
                                }
                                bookingsWeek.value[dkey].push(res);
                            }
                        }
                    }
                }
            }
        }

        bookings.value = res;

    }

    let refreshInterval;
    const refreshEveryS = 20, refreshCheckEveryS = 5, retries = 5, forceUpdateEveryMin = 30;
    let failCount = 0;
    function startRefresh(){
        refreshInterval = setInterval(async function(){
            if(!lastRefresh){
                return;
            }
            const now = new Date()
            if(now - lastRefresh >= refreshEveryS * 1000){
                try{
                    await getBookings(modelValue.value, true, now - lastRefresh > forceUpdateEveryMin * 60 * 1000);
                    failCount = 0;
                }
                catch(e){
                    failCount++;
                    if(failCount > retries){
                        Notify.create({
                            message: "Booking refreshing failed and was stopped",
                            type: "negative",
                            timeout: 0,
                            actions: [
                                {
                                    label: "Dismiss"
                                },
                                {
                                    label: "Try again",
                                    handler(){
                                        failCount--;
                                        startRefresh();
                                    }
                                }
                            ]
                        });
                        clearInterval(refreshInterval);
                    }
                }
            }
        }, refreshCheckEveryS * 1000);
    }
    onMounted(function(){
        if(autoRefresh.value){
            startRefresh()
        }
    });

    watch(autoRefresh, function(val){
        if(val && !refreshInterval){
            startRefresh();
        }
        else{
            clearInterval(refreshInterval);
            refreshInterval = null;
        }
    });

    onUnmounted(function(){
        clearInterval(refreshInterval);
    });


    return {
        modelValue, bookings, bookingsWeek, getBookings, // dayPadding,
    }

}


export function day(modelValue, bookingForm, resources, permissions, getBookings, bookings, initEvent, urlName, bookingColor, filter){
    const events = ref([]);
    const moveMenu = ref(false);
    const moveMenuTarget = ref(null);
    const moveEvent = ref(null);
    const moveTimestamp = ref(null);

    const bookingData = ref(null);
    const bookingObject = ref(null);

    const dayBookings = computed(function(){
        const db = bookings.value[modelValue.value];
        return db || {};
    });

    const actionUrl = ref(""), actionIdUrl = ref("");

    urls([`${urlName.value}-actions`, [`${urlName.value}-actions`, ["0000"]]]).then(([u, uid])=>{
        actionUrl.value = u;
        actionIdUrl.value = uid;
    });


    function getStyle(event){
        const ret = {
            position: 'absolute',
            background: 'white',
            left: `${event.left}%`,
            width: `${event.width}%`,
            // top: '6px',
        };
        if(event.event.type == "groupSpan"){
            ret["pointer-events"] = "none";
        }
        return ret;
    }

    function processEvent(evt, date, scope, stack){
        let duration = evt.duration;
        const attrs = {};
        let startH = 0, startM = 0;
        let maxDuration;
        if(evt.whole_day){
            const sd = new Date(`$${evt.date} 00:00`);
            const ed = new Date(`$${evt.end} 00:00`);
            if(sd < date){
                attrs.icon = "fa fa-angle-left";
            }
            if(ed > date){
                attrs['icon-right'] = "fa fa-angle-right";   
            }
        }
        else{
            if(evt.date < date){ // if event start previous day
                attrs.icon = "fa fa-angle-left";
                duration = (evt.end.getTime() - date.getTime()) / (60 * 60 * 1000);
            }
            else{
                startH = evt.date.getHours();
                startM = evt.date.getMinutes();
            }
            maxDuration = 24 - (startH + startM / 60);
            if(duration > maxDuration){
                attrs["icon-right"] = "fa fa-angle-right";
            }
        }


        return {
            left: scope.timeStartPosX(startH, startM),
            width: scope.timeDurationWidth((evt.whole_day ? 24 : Math.min(maxDuration, duration)) * 60),
            style: {
                top: `${0.2 * (stack + 1) + 1.5 * stack }rem`,
            },
            attrs
        };
    }

    function getEvents(scope){
        const res = [];
        const resId = scope.resource.id;
        // const resourceEvents = (dayBookings.value[resId] || []).filter(function(evt){
        //     return !evt.rejected || showRejected.value;
        // });
        const resourceEvents = (dayBookings.value[resId] || []).filter(filter);
        const date = timestamp2date(modelValue.value);
        if(scope.resource.parent){
            // const parent = resMap.value[scope.resource.parent];
            const groupEvents = dayBookings.value[scope.resource.parent] || [];
            for(const ge of groupEvents){
                // if(ge.rejected && !showRejected.value){
                if(!filter(ge)){
                    continue;
                }
                res.push({
                    event: {
                        type: "groupSpan",
                        rejected: ge.rejected,
                    },
                    color: "secondary",
                    resource: resId,
                    // chipLabel: `(${parent.label})`,
                    ...processEvent(ge, date, scope, 0),
                });
            }
        }

        const stackMap = getStackMap(resourceEvents);

        if(resourceEvents && resourceEvents.length){

            for(const evt of resourceEvents){
                res.push({
                    event: evt,
                    color: bookingColor(evt),
                    resource: resId,
                    ...processEvent(evt, date, scope, stackMap[evt.id])
                });
            }
        }

        resMap.value[resId].height = `${1.9 + 1.7 * Math.max(...Object.values(stackMap))}rem`

        return res
    }

    const resMap = computed(function(){
        const res = {};
        if(resources.value === false){
            return res;
        }
        for(const d of resources.value){
            res[d.id] = d;
            if(d.children){
                for(const ch of d.children){
                    res[ch.id] = ch;
                }
            }
        }
        return res;
    });

    function onDrop(evt, type, {scope}){
        if(scope.timestamp.date == moveEvent.value.timestamp.date){
            return;
        }
        moveTimestamp.value = scope.timestamp;
        moveMenuTarget.value = evt.target;
        moveMenu.value = true;
    }

    const dragging = ref(false);

    function onDragStart(evt, booking, resource, timestamp){
        dragging.value = true;
        moveEvent.value = {
            event: booking,
            resource: resource?.id,
            timestamp,
        }
        evt.dataTransfer.dropEffect = 'copy';
        evt.dataTransfer.effectAllowed = 'move';
    }

    function onDragEnd(){
        dragging.value = false;
    }

    function onDragEnter(e){
        e.preventDefault();
        return true;
    }

    function onDragOver(e){
        e.preventDefault();
        return true;
    }

    // function moveCopyEvent(){
    //     const event = {...moveEvent.value.event};
    //     const date = new Date(event.date.getTime());
    //     const {year, day, month} = moveTimestamp.value;
    //     date.setFullYear(year);
    //     date.setMonth(month - 1);
    //     date.setDate(day);
    //     event.date = date;

    //     return {...moveEvent.value, event};

    // }

    function timeShift(evt){
        let bf;
        if(evt.whole_day){
            bf = new Date(`${evt.date} 00:00`);
            // const bt = new Date(`${evt.end} 00:00`);
            // duration = (bt - bf) / (1000 * 60 * 60);
        }
        else{
            bf = new Date(evt.date.getTime());
            // duration = evt.duration;
        }
        const {year, day, month} = moveTimestamp.value;
        bf.setFullYear(year);
        bf.setMonth(month - 1);
        bf.setDate(day);
        const bt = new Date(bf.getTime() + evt.duration * 60 * 60 * 1000);
        const fmt = evt.whole_day ? ddfmt : dfmt;
        return {
            booked_from: date.formatDate(bf, fmt),
            booked_to: date.formatDate(bt, fmt),
        };
    }

    function move(){
        const evt = moveEvent.value.event;
        modifyEvent(moveEvent.value.event, timeShift(evt), true);
    }

    function clone(){
        const evt = moveEvent.value.event;
        const data = {
            ...evt,
            ...timeShift(evt),
            user: permissions.value.change_user ? evt.user : permissions.value.user_id,
        };
        bookingObject.value = null;
        bookingData.value = data;
    }

    const canMove = computed(function(){
        if(permissions.value.book){
            const event = moveEvent.value.event;
            if(event.user == permissions.value.user_id || permissions.value.modify_others){
                return true;
            }
        }
        return false;
    });

    const canClone = computed(function(){
        return permissions.value.book;
    });

    let initEventResolved = false;
    watch(modelValue, async function(){
        await getBookings(modelValue.value);

        if(initEvent.value && !initEventResolved){
            const evt = parseInt(initEvent.value);
            for(const resources of Object.values(bookings.value)){
                for(const rid of Object.keys(resources)){
                    for(const booking of resources[rid]){
                        if(booking.id == evt){
                            modifyEvent(booking);
                            initEventResolved = true;
                            return;
                        }
                    }
                }
            }
            initEventResolved = true;
        }
    }, {immediate: true});

    function addBooking(){
        const st = new Date(`${modelValue.value} 12:00`).getTime();
        bookingData.value = {
            booked_from: date.formatDate(st, dfmt),
            booked_to: date.formatDate(st + 2 * 60 * 60 * 1000, dfmt),
        };
        bookingObject.value = null;
        if(resources.value.length == 0){
            Notify.create({
                message: "No resources found to be booked",
                type: "info",
            })
        }
    }

    function clickTime({scope}){
        const bf = new Date(`${modelValue.value} ${scope.time}`);
        bookingData.value = {
            resource: scope.resource.id,
            booked_from: date.formatDate(bf, dfmt),
            booked_to: date.formatDate(new Date(bf.getTime() + 2 * 60 * 60 * 1000), dfmt),
        };
        bookingObject.value = null;
    }
    
    function modifyEvent(evt, data, dragMove=false){
        bookingObject.value = evt;
        const bd = data || {};
        if(!bd.booked_from){
            bd.booked_from = evt.whole_day ? evt.date : date.formatDate(evt.date, dfmt);
        }
        if(!bd.booked_to){
            bd.booked_to = evt.whole_day ? evt.end : date.formatDate(evt.end, dfmt);
        }
        if(dragMove){
            bd._move = true;
        }
        bookingData.value = bd;
    }


    return {
        modelValue, events,
        getStyle, getEvents, 
        resourceMap: resMap,
        onDrop, onDragStart, onDragEnter, onDragOver, onDragEnd, dragging, moveMenu, moveMenuTarget,
        move, clone, canMove, canClone,
        bookingData, bookingObject, addBooking, clickTime, modifyEvent,
    }
}
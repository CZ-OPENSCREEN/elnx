import {watch, ref, computed, nextTick, onMounted, onUnmounted} from "vue";
import {Notify, Cookies, Dialog, date} from "quasar";
import axios from "axios";
// import DateFormat from "date-format";

import {today} from '@quasar/quasar-ui-qcalendar/src/index.js';

import {urls, hasKey} from "/src/screenx/utils";

const dfmt = "YYYY-MM-DD HH:mm";

function timestamp2date(ts){
    const [year, month, day] = ts.split("-").map(x=>parseInt(x));
    return new Date(year, month - 1, day);
}


export function common(calendar, urlName){
    // const actionUrl = ref(""), actionIdUrl = ref(""),
    const resources = ref([]);
    const dayEvents = ref([]);

    // const selectedDay = ref(null);

    urls(`${urlName.value}-resources`).then(url=>{
        axios.get(url).then(({data})=>{
            resources.value = data.resources;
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

export function month(modelValue, initDay, urlName){
    // const modelValue = ref(today());
    const bookings = ref({});
    const actionUrl = ref("");

    const urlPromise = urls(`${urlName.value}-actions`).then(url=>{
        actionUrl.value = url;
        getBookings(initDay.value);
    });
    
    let lastRefresh, lastBooking, lastUpdate;
    async function getBookings(month=null, forceCheck=false, forceUpdate=false){
        await urlPromise;
        month = month === null ? today() : modelValue.value;
        // const cdate = new Date(month);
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
        // lastBooking = cdate;
        const _lastBooking = lastBooking;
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
        for(const day of Object.keys(res)){
            const resources = res[day];
            for(const did of Object.keys(resources)){
                const dbookings = resources[did];
                for(const db of dbookings){
                    const start = new Date(db.date);
                    db.date = start
                    db.end = new Date(start.getTime() + db.duration * 60 * 60 * 1000);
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
    onMounted(startRefresh);

    onUnmounted(function(){
        clearInterval(refreshInterval);
    });


    return {
        modelValue, bookings, getBookings
    }

}


export function day(modelValue, bookingForm, resources, permissions, getBookings, bookings, initEvent, urlName){
    // const modelValue = ref(null);
    const events = ref([]);
    // const readonly = ref(false);
    // const deviceError = ref(null);
    // const submitLoading = ref(false);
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

    // const {data, errors, fieldCfg, getData, getErrors: _getErrors, fieldsCfg} = form(
    //     bookingForm,
    //     function(name, field, cfg){
    //         if(readonly.value){
    //             cfg.readonly = true;
    //         }
    //     }
    // );

    // function getErrors(e){
    //     const res = _getErrors(e);
    //     let de = null;
    //     if(e){
    //         const errs = []
    //         errs.push(...(e.device || []))
    //         errs.push(...(e.group || []))
    //         if(errs.length){
    //             de = errs.join("; ");
    //         }
    //     }
    //     deviceError.value = de;
    //     return res;
    // }
    // const user = data.value.user;
    // let currentEdit;
    // data.value = null;

    const actionUrl = ref(""), actionIdUrl = ref("");

    const urlsPromise = urls([`${urlName.value}-actions`, [`${urlName.value}-actions`, ["0000"]]]).then(([u, uid])=>{
        actionUrl.value = u;
        actionIdUrl.value = uid;
    });


    // async function handleResponse(resp, repeating_val=null){
    //     try{
    //         const respData = (await resp).data;
    //         if(respData.clash_approve_needed){
    //             errors.value = getErrors();
    //             const clashLi = [];
    //             for(const [d, t, ct] of respData.passable_clashes){
    //                 clashLi.push(`<li>${ct != 'booking' ? `(${ct})` : ''} ${d}: ${new Date(t).toLocaleString()}</li>`);
    //             }
    //             Dialog.create({
    //                 title: 'Passable booking clash',
    //                 message: `
    //                     <p>Passable clashes detected. Do you really want to create this booking?<p>
    //                     <p>Clashes:</p>
    //                     <ul>
    //                         ${clashLi.join('')}
    //                     </ul>
    //                 `,
    //                 cancel: true,
    //                 persistent: true,
    //                 html: true,
    //             }).onOk(data=>{
    //                 _confirmBooking(repeating_val, true);
    //             });
    //         }
    //         else{
    //             if(respData.message){
    //                 Notify.create({
    //                     message: respData.message,
    //                     type: respData.status ? "positive": "negative",
    //                 })
    //             }
    //             if(respData.form && respData.form.errors && Object.keys(respData.form.errors).length){
    //                 const errs = respData.form.errors;
    //                 errors.value = getErrors(errs);
    //                 if(hasKey(errs, "__all__")){
    //                     for(const message of errs["__all__"]){
    //                         Notify.create({
    //                             type: "negative",
    //                             message,
    //                         });
    //                     }
    //                 }
    //             }

    //             if(respData.clashes){
    //                 data.value.clashes = respData.clashes;
    //             }
    //             else{
    //                 data.value.clashes = null;   
    //             }

    //             if(respData.status){
    //                 data.value = null;
    //             }
    //         }
    //         getBookings(modelValue.value, true, true);
    //     }
    //     catch(e){
    //         let message;
    //         if(e.response.status == 403){
    //             message = "Permission denied";
    //         }
    //         else{
    //             message = String(e);
    //         }
    //         Notify.create({
    //             type: "negative",
    //             message,
    //         });
    //     }
    //     submitLoading.value = false;
    // }


    // async function _confirmBooking(repeating=null, clash_approve=false){
    //     if(clash_approve){
    //         data.value.clash_approve = true;
    //         await nextTick()
    //     }
    //     const fd = new FormData(bookingFormEl.value.$el);
    //     if(repeating){
    //         fd.set("repeating", repeating);
    //     }
    //     fd.set("timezone", Intl.DateTimeFormat().resolvedOptions().timeZone);
    //     let resp;
    //     const bid = data.value.id;
    //     submitLoading.value = true;
    //     if(bid){
    //         resp = axios.put(actionIdUrl.value.replace("0000", bid), fd, {
    //             headers: {
    //                 "X-CSRFToken": Cookies.get("csrftoken"),
    //             }
    //         });
    //     }

    //     else{
    //         fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
    //         resp = axios.post(actionUrl.value, fd);

    //     }
    //     handleResponse(resp, repeating);
    // }

    // function confirmRepating(title, all=true, reason=false){
    //     const items = [
    //         {label: "Only this booking", value: "this"},
    //         {label: "This and following bookings", value: "follow"},
    //     ]
    //     if(all){
    //         items.push(
    //             {label: "All bookings", value: "all"},
    //         );
    //     }
    //     let prompt = null;
    //     // if(reason){
    //     //     prompt = {
    //     //         model: "",
    //     //         type: "textarea",
    //     //         label: "Deletion reason (optional)"
    //     //     };
    //     // }
    //     return new Promise((resolve)=>{
    //         Dialog.create({
    //             title: `${title} repeating booking`,
    //             options: {
    //                 type: "radio",
    //                 model: "this",
    //                 items,
    //             },
    //             // prompt,
    //             cancel: true,
    //             persistent: true,
    //         }).onOk(data=>{
    //             resolve(data);
    //         }).onCancel(()=>{
    //             resolve(null);
    //         });
    //     })
    // }

    // async function confirmBooking(){
    //     if(!(await bookingFormEl.value.validate())){
    //         return;
    //     }
    //     if(data.value.id && data.value.repeat){
    //         const {date, start, duration, period: cPeriod, repetitions: cRep} = currentEdit.event;
    //         const fr = `${date} ${start}`;
    //         const toDate = new Date(new Date(fr).getTime() + duration * 60 * 60 * 1000);
    //         let timeChange = false;
    //         const {booked_from, booked_to, period, repetitions} = data.value;
    //         if(fr != booked_from || toDate.getTime() != new Date(booked_to).getTime() || period != cPeriod || repetitions != cRep){
    //             timeChange = true;
    //         }

    //         const cf = await confirmRepating("Modify", !timeChange);
    //         if(cf){
    //             _confirmBooking(cf);
    //         }
    //     }
    //     else{
    //         _confirmBooking();
    //     }
        
    // }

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

    // function parseTime(t){
    //     const [, h, m] = t.match(/(\d+):(\d+)/);
    //     return [parseInt(h), parseInt(m)];
    // }

    function processEvent(evt, date, scope, stack){
        let duration = evt.duration;
        const attrs = {};
        let startH, startM;
        if(evt.date < date){ // if event start previous day
            attrs.icon = "fa fa-angle-left";
            startH = 0;
            startM = 0;
            duration = (evt.end.getTime() - date.getTime()) / (60 * 60 * 1000);
        }
        else{
            startH = evt.date.getHours();
            startM = evt.date.getMinutes();
        }

        const maxDuration = 24 - (startH + startM / 60);
        if(duration > maxDuration){
            attrs["icon-right"] = "fa fa-angle-right";
        }

        return {
            left: scope.timeStartPosX(startH, startM),
            width: scope.timeDurationWidth(Math.min(maxDuration, duration) * 60),
            style: {
                top: `${0.2 * (stack + 1) + 1.5 * stack }rem`,
            },
            attrs
        };
    }

    function getEvents(scope){
        const res = [];
        const resId = scope.resource.id;
        const resourceEvents = dayBookings.value[resId];
        const date = timestamp2date(modelValue.value);
        if(scope.resource.parent){
            const parent = resMap.value[scope.resource.parent];
            const groupEvents = dayBookings.value[scope.resource.parent] || [];
            for(const ge of groupEvents){
                res.push({
                    event: {
                        type: "groupSpan",
                    },
                    chipLabel: `(${parent.label})`,
                    ...processEvent(ge, date, scope, 0),
                });
            }
        }
        const stackMap = new Map([[0, []]]);
        if(resourceEvents && resourceEvents.length){

            for(const evt of resourceEvents){
                let placed = false;
                let stack;
                for(const [st, evts] of stackMap){
                    let clash = false
                    for(const pevt of evts){
                        if(pevt.end > evt.date){
                            clash = true;
                            break;
                        }
                    }
                    if(!clash){
                        evts.push(evt);
                        stack = st;
                        placed = true;
                        break;
                    }
                }
                if(!placed){
                    stack = Math.max(...stackMap.keys()) + 1;
                    stackMap.set(stack, [evt])
                }
                const chipLabel = `${evt.username}: ${evt.label || evt.project_name || '-'}`
                res.push({
                    label: evt.label,
                    username: evt.username,
                    user: evt.user,
                    userid: evt.userid,
                    project: evt.project_name,
                    event: evt,
                    resource: resId,
                    chipLabel,
                    ...processEvent(evt, date, scope, stack)
                });
            }
        }

        resMap.value[resId].height = `${1.9 + 1.7 * Math.max(...stackMap.keys())}rem`

        return res
    }

    // function modifyEvent(event){
    //     const evt = event.event;
    //     // currentEdit = event;
    //     // readonly.value = false;

    //     // if(!permissions.value.administrate){
    //     //     const approve = evt.type == 'request' && permissions.value.approve;
    //     //     if(evt.type != 'booking' && !approve){
    //     //         readonly.value = true;
    //     //     }
    //     //     if(evt.userid != permissions.value.user_id && !permissions.value.modify_others){
    //     //         if(approve){
    //     //             readonly.value = true;
    //     //         }
    //     //         else{
    //     //             return
    //     //         }
    //     //     }
    //     // }

    //     const {date: dateStart, start, duration} = evt;
    //     const booked_from = `${date.formatDate(dateStart, "YYYY-MM-DD HH:mm")}`;
    //     const bfd = new Date(booked_from);
    //     const btd = new Date(bfd.getTime() + duration * 60 * 60 * 1000);
    //     const d = {
    //         repeat: Boolean(evt.period),
    //         endless: evt.repetitions == 0,
    //         repetitions: evt.repetitions == 0 ? 5 : evt.repetitions,
    //         booked_from,
    //         booked_to: date.formatDate(btd, "YYYY-MM-DD HH:mm"),
    //         ...evt,
    //         user: evt.userid,
    //     };
    //     const resource = resMap.value[event.resource];
    //     // bookingDevice.value = [deviceItem(resource)];
    //     // d[resource.type] = resource.pk; // device or group
        
    //     // data.value = getData(d);
    //     // errors.value = getErrors();
    // }

    // function _deleteEvent(id, repeating=null){
    //     const resp = axios.delete(actionIdUrl.value.replace("0000", id), {
    //         headers: {
    //             "X-CSRFToken": Cookies.get("csrftoken"),
    //         },
    //         data: repeating === null ? null : {
    //             repeating,
    //         }
    //     });
    //     handleResponse(resp);
    // }

    // async function deleteEvent(id){
    //     if(data.value.repeat){
    //         const cf = await confirmRepating("Delete", true, true);
    //         if(cf){
    //             _deleteEvent(id, cf);
    //         }
    //     }
    //     else{
    //         Dialog.create({
    //             title: "Confirm event deletion",
    //             message: "Are you sure you want to delete this event?",
    //             cancel: true,
    //         }).onOk(()=>{
    //             _deleteEvent(id);
    //         });
    //     }
    // }

    const resMap = computed(function(){
        const res = {};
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

    // const currentResource = computed(function(){
    //     if(data.value.device || data.value.group){
    //         const did = data.value.device ? `device-${data.value.device}` : `group-${data.value.group}`;
    //         return resMap.value[did].label;
    //     }

    // });

    function approve(type){
        function proceed(reason=null){
            const resp = axios.patch(
                actionIdUrl.value.replace("0000", data.value.id),
                {
                    type: type ? 'approve' : 'reject',
                    reason,
                },
                {
                    headers: {
                        "X-CSRFToken": Cookies.get("csrftoken"),
                    },
                }
            );
            handleResponse(resp);
        }

        if(!type){
            Dialog.create({
                title: `Confirm booking rejection`,
                prompt: {
                    model: "",
                    type: "textarea",
                    label: "Rejection reason (optional)"
                },
                cancel: true,
                persistent: true,
            }).onOk(data=>{
                proceed(data);
            });
        }
        else{
            proceed();
        }
    }

    function onDrop(evt, type, scope){
        if(scope.timestamp.date == moveEvent.value.timestamp.date){
            return;
        }
        moveTimestamp.value = scope.timestamp;
        moveMenuTarget.value = evt.target;
        moveMenu.value = true;
    }

    const dragging = ref(false);

    function onDragStart(evt, booking, device, timestamp){
        dragging.value = true;
        moveEvent.value = {
            event: booking,
            resource: device.id,
            timestamp,
        }
        evt.dataTransfer.dropEffect = 'copy';
        evt.dataTransfer.effectAllowed = 'move';
    }

    function onDragEnd(evt){
        dragging.value = false;
    }

    function onDragEnter(e, i){
        e.preventDefault();
        return true;
    }

    function onDragOver(e, i){
        e.preventDefault();
        return true;
    }

    function moveCopyEvent(){
        const event = {...moveEvent.value.event};
        const date = new Date(event.date.getTime());
        const {year, day, month} = moveTimestamp.value;
        date.setFullYear(year);
        date.setMonth(month - 1);
        date.setDate(day);
        event.date = date;

        return {...moveEvent.value, event};

    }

    function timeShift(evt){
        const bf = new Date(evt.date.getTime());
        const {year, day, month} = moveTimestamp.value;
        bf.setFullYear(year);
        bf.setMonth(month - 1);
        bf.setDate(day);
        const bt = new Date(bf.getTime() + evt.duration * 60 * 60 * 1000);
        return {
            booked_from: date.formatDate(bf, dfmt),
            booked_to: date.formatDate(bt, dfmt),
        };
    }

    function move(){
        const evt = moveEvent.value.event;
        
        modifyEvent(moveEvent.value, timeShift(evt));
        // modifyEvent(moveCopyEvent());
    }

    function clone(){
        const evt = moveEvent.value.event;
        const data = {
            ...evt,
            ...timeShift(evt),
            user: permissions.value.change_user ? evt.user : permissions.value.user_id,
        };
        bookingData.value = data;
        // const evt = moveCopyEvent().event;
        // const dateFrom = evt.date;
        // const dateTo = new Date(dateFrom.getTime() + evt.duration * 60 * 60 * 1000);
        // const repeat = Boolean(evt.period);
        // const d = {
        //     ...evt,
        //     user: permissions.value.change_user ? evt.userid : window.USER.pk,
        //     booked_from: date.formatDate(dateFrom, "YYYY-MM-DD HH:mm"),
        //     booked_to: date.formatDate(dateTo, "YYYY-MM-DD HH:mm"),
        //     id: undefined,
        //     repeat,
        //     endless: repeat && evt.repetitions == 0,
        // }
        // // bookingDevice.value = [deviceItem(resMap.value[moveEvent.value.resource])];
        // // data.value = getData(d);
        // // errors.value = getErrors();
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

    // const bookingDevice = ref([]);

    // function deviceItem(d, g=null){
    //     let label = d.label;
    //     if(d.children){
    //         label = `${label} (group)`
    //     }
    //     else if(g){
    //         label = `${label} (group: ${g.label})`;
    //     }
    //     return {
    //         id: d.id,
    //         label,
    //         pk: d.pk,
    //         type: d.type,
    //     }
    // }


    // function getDeviceOptions(filter=null){
    //     const res = [];

    //     function fltr(d){
    //         if(filter){
    //             return d.label.toLowerCase().includes(filter.toLowerCase());
    //         }
    //         return true;
    //     }

    //     for(const r of resources.value){
    //         if(fltr(r)){
    //             res.push(deviceItem(r));
    //         }
    //         if(r.children){
    //             for(const ch of r.children){
    //                 if(fltr(ch)){
    //                     res.push(deviceItem(ch, r));
    //                 }
    //             }
    //         }
    //     }
    //     return res;
    // }
    // const deviceOptions = ref(getDeviceOptions());

    // function deviceFilter(val, update){
    //     deviceOptions.value = getDeviceOptions(val);
    //     update();
    // }

    let initEventResolved = false;
    watch(modelValue, async function(){
        await getBookings(modelValue.value);

        if(initEvent.value && !initEventResolved){
            const evt = parseInt(initEvent.value);
            for(const resources of Object.values(bookings.value)){
                for(const did of Object.keys(devices)){
                    for(const booking of devices[did]){
                        if(booking.id == evt){
                            modifyEvent({
                                event: booking, resource: did
                            });
                            initEventResolved = true;
                            return;
                        }
                    }
                }
            }
            initEventResolved = true;
        }
    });

    // watch(bookingDevice, function(val){
    //     if(!data.value){
    //         return;
    //     }
    //     const devs = [], groups = [];
    //     for(const v of val){
    //         if(v.type == 'device'){
    //             devs.push(v.pk);
    //         }
    //         else{
    //             groups.push(v.pk);
    //         }
    //     }
    //     data.value.device = devs.join(",");
    //     // data.value.group = groups.join(",");

    // }, {immediate: true});

    function addBooking(){
        // bookingDevice.value = [];
        // clickTime({
        //     scope: {
        //         time: "12:00:00",
        //     }
        // })
        const st = new Date(`${modelValue.value} 12:00`).getTime();
        bookingData.value = {
            booked_from: date.formatDate(st, dfmt),
            booked_to: date.formatDate(st + 2 * 60 * 60 * 1000, dfmt),
        };
        bookingObject.value = null;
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
    
    function modifyEvent(evt, data){
        bookingObject.value = evt.event;
        bookingData.value = data || {};
    }


    return {
        // data, fieldCfg, fieldsCfg, clickTime, currentResource, bookingDevice, deviceError, deviceOptions, deviceFilter,
        // deleteEvent, confirmBooking, approve, submitLoading, readonly, 
        modelValue, events,
        getStyle, getEvents, 
        resourceMap: resMap,
        onDrop, onDragStart, onDragEnter, onDragOver, onDragEnd, dragging, moveMenu, moveMenuTarget,
        move, clone, canMove, canClone,
        bookingData, bookingObject, addBooking, clickTime, modifyEvent,
    }
}
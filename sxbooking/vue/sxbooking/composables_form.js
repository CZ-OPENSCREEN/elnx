import axios from "axios";
import {computed, ref, watch, nextTick} from "vue";
import {date as qdate, Cookies, Notify, Dialog} from "quasar";
import {form} from "@maddogcz/djangoforms";

import {hasKey, urls} from "@screenx/core/utils";
import MultiDialog from "@screenx/core/components/MultiDialog";

import {periodLabel, parseMonthlyVals, dayOrd} from "./composables_calendar";

const dfmt = "YYYY-MM-DD HH:mm";

export default function(bookingForm, date, initData, booking, readonly, bookingFormEl, urlName, emit){
    const {data, errors, getData, getErrors, fieldsCfg} = form(
        bookingForm,
        function(name, field, cfg){
            if(name != "user"){
                cfg.readonly = readonly;
            }
            // if(readonly.value){
            //     cfg.readonly = true;
            // }
        }
    );

    const actionUrl = ref(""), actionIdUrl = ref("");

    const urlsPromise = urls([`${urlName.value}-actions`, [`${urlName.value}-actions`, ["0000"]]]).then(([u, uid])=>{
        actionUrl.value = u;
        actionIdUrl.value = uid;
    });

    const objVals = {};
    if(booking.value){
        for(const k of Object.keys(booking.value)){
            if(hasKey(bookingForm.value.fields, k)){
                objVals[k] = booking.value[k];
            }
        }
        const bf = booking.value.date;
        
        if(booking.value.whole_day){
            objVals.booked_from = booking.value.date;
            objVals.booked_to = booking.value.end;
        }
        else{
            objVals.booked_from = qdate.formatDate(bf, dfmt);
            objVals.booked_to = qdate.formatDate(new Date(
                bf.getTime() + booking.value.duration * 60 * 60 * 1000
            ), dfmt);
        }
    }

    const fields = fieldsCfg();

    data.value = {...data.value, ...objVals, ...initData.value};

    const submitLoading = ref(false);

    const plabel = periodLabel(bookingForm);

    const periodOptions = computed(function(){
        const res = [];
        const dayVal = new Date(data.value.booked_from);
        for(const opt of fields.period.options){
            const match = parseMonthlyVals(opt.value)
            if(match){
                const [, mod] = match;
                switch(mod){
                    case undefined:
                        res.push({...opt, label: plabel(opt.value, dayVal)});
                        break;
                    case "ord": {
                        const ord = dayOrd(dayVal);
                        if(ord < 5){
                            res.push({...opt, label: plabel(opt.value, dayVal)});
                        }
                        break;
                    }
                    case "last": {
                        const dcheck = new Date(dayVal.getTime() + 7 * 24 * 60 * 60 * 1000);
                        if(dayVal.getMonth() != dcheck.getMonth()){
                            res.push({...opt, label: plabel(opt.value, dayVal)});
                        }
                        break;
                    }
                }   
            }
            else{
                res.push(opt);
            }

        }
        return res;
    });

    const booked_from = computed(function(){
        return data.value?.booked_from;
    });

    watch(booked_from, function(val){
        const match = parseMonthlyVals(data.value?.period || "");
        if(match){
            const [eo, mod] = match;
            if(
                mod == "last"
                && periodOptions.value.filter(x=>x.value == `${eo}monthly_last`).length == 0
            ){
                data.value.period = `${eo || ''}monthly_ord`
            }

            if(mod == "ord" && dayOrd(new Date(val)) > 4){
                data.value.period = `${eo || ''}monthly_last`;
            }
        }
    });

    function dateLimit(date){
        return date.replaceAll("/", "-") >= data.value.booked_from;
    }

    async function handleResponse(resp, repeating_val=null){
        try{
            const respData = (await resp).data;
            if(respData.clash_approve_needed){
                errors.value = getErrors();
                const clashLi = [];
                for(const [d, t, ct] of respData.passable_clashes){
                    clashLi.push(`<li>${ct != 'booking' ? `(${ct})` : ''} ${d}: ${new Date(t).toLocaleString()}</li>`);
                }
                Dialog.create({
                    component: MultiDialog,
                    componentProps: {
                        title: 'Passable booking clash',
                        content: {
                            message: `
                                <p>Passable clashes detected. Do you really want to create this booking?<p>
                                <p>Clashes:</p>
                                <ul>
                                    ${clashLi.join('')}
                                </ul>
                            `,
                            html: true,
                        },
                        cancel: true,
                        persistent: true,
                    }
                }).onOk(()=>{
                    _confirmBooking(repeating_val, true);
                });
            }
            else{
                if(respData.message){
                    Notify.create({
                        message: respData.message,
                        type: respData.status ? "positive": "negative",
                    })
                }
                if(respData.form && respData.form.errors && Object.keys(respData.form.errors).length){
                    const errs = respData.form.errors;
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

                if(respData.clashes){
                    data.value.clashes = respData.clashes;
                }
                else{
                    data.value.clashes = null;   
                }

                if(respData.status){
                    emit("refresh");
                }
            }
        }
        catch(e){
            let message;
            if(e.response && e.response.status == 403){
                message = "Permission denied";
            }
            else{
                message = String(e);
            }
            Notify.create({
                type: "negative",
                message,
            });
        }
        submitLoading.value = false;
    }


    async function _confirmBooking(repeating=null, clash_approve=false){
        if(clash_approve){
            data.value.clash_approve = true;
            await nextTick()
        }
        const fd = new FormData(bookingFormEl.value.$el);
        if(repeating){
            fd.set("repeating", repeating);
        }
        fd.set("timezone", Intl.DateTimeFormat().resolvedOptions().timeZone);
        let resp;
        // const bid = data.value.id;
        submitLoading.value = true;
        if(booking.value){
            await urlsPromise;
            resp = axios.put(actionIdUrl.value.replace("0000", booking.value.id), fd, {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            });
        }

        else{
            fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
            resp = axios.post(actionUrl.value, fd);

        }
        handleResponse(resp, repeating);
    }

    const rejectionReasonContent = {
        type: "input",
        props: {
            label: "Deletion reason (optional)",
            type: "textarea",
        }
    };

    function confirmRepating(title, all=true, reason=false){
        const items = [
            {label: "Only this booking", value: "this"},
            {label: "This and following bookings", value: "follow"},
        ]
        if(all){
            items.push(
                {label: "All bookings", value: "all"},
            );
        }
        // let prompt = null;
        // if(reason){
        //     prompt = {
        //         model: "",
        //         type: "textarea",
        //         label: "Deletion reason (optional)"
        //     };
        // }
        const content = [
            {
                type: "options",
                model: "this",
                props: {
                    options: items,
                },
            },
        ];

        if(reason){
            content.push({...rejectionReasonContent});
        }

        return new Promise((resolve)=>{
            Dialog.create({
                component: MultiDialog,
                componentProps: {
                    title: `${title} repeating booking`,
                    content,
                    cancel: true,
                    persistent: true,
                }
            }).onOk(([repeat, reason])=>{
                resolve([repeat, reason]);
                // if(reason){
                // }
                // else{
                //     resolve(repeat);
                // }
            }).onCancel(()=>{
                resolve(null);
            });
        })
    }

    async function confirmBooking(){
        if(!(await bookingFormEl.value.validate())){
            return;
        }
        if(booking.value && data.value.repeat){
            const {date: bf, end: bt, period: bp, repetitions: brep, whole_day} = booking.value;
            const {booked_from, duration, period: dp, repetitions: drep} = data.value;
            const df = new Date(booked_from);
            const dt = new Date(df.getTime() + duration * 60 * 60 * 1000);+
            console.log(bf, bt);
            let timeChange = false;
            if(whole_day != data.value.whole_day){
                timeChange = true;
            }
            else if(
                (!whole_day && (bf.getTime() != df.getTime() || bt.getTime() != dt.getTime()))
                || bp != dp || brep != drep
            ){
                timeChange = true;
            }
            const resp = await confirmRepating("Modify", !timeChange);
            if(resp){
                const [cf] = resp;
                _confirmBooking(cf);
            }
        }
        else{
            _confirmBooking();
        }
        
    }

    function approve(type){
        function proceed(reason=null){
            const resp = axios.patch(
                actionIdUrl.value.replace("0000", booking.value.id),
                {
                    type: type ? 'approve' : 'reject', reason,
                    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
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
                component: MultiDialog,
                componentProps: {
                    title: `Confirm booking rejection`,
                    content: {
                        ...rejectionReasonContent
                    },
                    cancel: true,
                    persistent: true,
                }
            }).onOk(data=>{
                proceed(data);
            });
        }
        else{
            proceed();
        }
    }

    function _deleteEvent(id, repeating=null, soft=false, reason=null){
        const resp = axios.delete(actionIdUrl.value.replace("0000", id), {
            headers: {
                "X-CSRFToken": Cookies.get("csrftoken"),
            },
            data: {
                repeating, reason, soft,
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            }
        });
        handleResponse(resp);
    }

    async function deleteEvent(id, soft=false){
        if(data.value.repeat){
            const resp = await confirmRepating("Delete", true, soft);
            if(resp){
                const [cf, reason] = resp;
                _deleteEvent(id, cf, soft, reason);
            }
        }
        else{
            Dialog.create({
                component: MultiDialog,
                componentProps: {
                    title: "Confirm event deletion",
                    content: {
                        message: "Are you sure you want to delete this event?",
                        ...(soft ? rejectionReasonContent : {}),
                    },
                    cancel: true,
                }

            }).onOk(reason=>{
                _deleteEvent(id, null, soft, reason);
            });
        }
    }

    async function cancelEvent(id){
        deleteEvent(id, true);
    }

    function syncDuration(val){
        try{
            const fr = new Date(data.value.booked_from);
            const to = new Date(val);
            data.value.duration = (to.getTime() - fr.getTime()) / (60 * 60 * 1000);
        }catch(e){
            console.log(e);
        }
    }

    function syncEndTime(val){
        const fr = new Date(data.value.booked_from);
        const et = new Date(fr.getTime() + parseFloat(val) * 60 * 60 * 1000);
        data.value.booked_to = qdate.formatDate(et, dfmt);
    }

    function updateEndTime(booked_to){
        if(qdate.extractDate(booked_to, "YYYY-MM-DD HH:mm").getTime() >= 0){
            syncDuration(booked_to);
        }
    }

    return {
        data, errors, getData, getErrors, fieldsCfg, confirmBooking,
        periodOptions, submitLoading, fields, dateLimit, deleteEvent, cancelEvent,
        syncDuration, syncEndTime, approve, updateEndTime
    };
}
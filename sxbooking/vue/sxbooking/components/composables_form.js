import {computed, ref, watch} from "vue";
import {date as qdate} from "quasar";
import {form} from "@maddogcz/djangoforms";

import {hasKey} from "/src/screenx/utils";

import {periodLabel, parseMonthlyVals, dayOrd} from "./composables_calendar";


export default function(bookingForm, date, initData, booking, readonly){
    // const errors = ref(null);

    const {data, errors, getData, getErrors, fieldsCfg} = form(
        bookingForm,
        function(name, field, cfg){
            if(readonly.value){
                cfg.readonly = true;
            }
        }
    );

    const objVals = {};
    if(booking.value){
        for(const k of Object.keys(booking.value)){
            if(hasKey(bookingForm.value.fields, k)){
                objVals[k] = booking.value[k];
            }
        }
        const bf = booking.value.date;
        const fmt = "YYYY-MM-DD HH:mm";
        objVals.booked_from = qdate.formatDate(bf, fmt);
        objVals.booked_to = qdate.formatDate(new Date(
            bf.getTime() + booking.value.duration * 60 * 60 * 1000
        ), fmt);
    }

    const fields = fieldsCfg();

    data.value = {...data.value, ...objVals, ...initData.value};

    const submitLoading = ref(false);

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

    const plabel = periodLabel(bookingForm);

    const periodOptions = computed(function(){
        const res = [];
        const dayVal = new Date(data.value.booked_from);
        for(const opt of fields.period.options){
            const match = parseMonthlyVals(opt.value)
            if(match){
                const [eo, mod] = match;
                switch(mod){
                    case undefined:
                        res.push({...opt, label: plabel(opt.value, dayVal)});
                        break;
                    case "ord":
                        const ord = dayOrd(dayVal);
                        if(ord < 5){
                            res.push({...opt, label: plabel(opt.value, dayVal)});
                        }
                        break;
                    case "last":
                        const dcheck = new Date(dayVal.getTime() + 7 * 24 * 60 * 60 * 1000);
                        if(dayVal.getMonth() != dcheck.getMonth()){
                            res.push({...opt, label: plabel(opt.value, dayVal)});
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
        return date.replaceAll("/", "-") > data.value.booked_from;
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
                    title: 'Passable booking clash',
                    message: `
                        <p>Passable clashes detected. Do you really want to create this booking?<p>
                        <p>Clashes:</p>
                        <ul>
                            ${clashLi.join('')}
                        </ul>
                    `,
                    cancel: true,
                    persistent: true,
                    html: true,
                }).onOk(data=>{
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
                    data.value = null;
                }
            }
            getBookings(modelValue.value, true, true);
        }
        catch(e){
            let message;
            if(e.response.status == 403){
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
        const bid = data.value.id;
        submitLoading.value = true;
        if(bid){
            resp = axios.put(actionIdUrl.value.replace("0000", bid), fd, {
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
        let prompt = null;
        // if(reason){
        //     prompt = {
        //         model: "",
        //         type: "textarea",
        //         label: "Deletion reason (optional)"
        //     };
        // }
        return new Promise((resolve)=>{
            Dialog.create({
                title: `${title} repeating booking`,
                options: {
                    type: "radio",
                    model: "this",
                    items,
                },
                // prompt,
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
        if(!(await bookingFormEl.value.validate())){
            return;
        }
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

    return {
        data, errors, getData, getErrors, fieldsCfg, confirmRepating, confirmBooking,
        periodOptions, submitLoading, fields, dateLimit
    };
}
import {computed, watch} from "vue";
import {date} from "quasar";

import {hasKey, keySort} from "/src/screenx/utils";

export default function(currentDay, bookings, devices, bookingData, resourceMap, bookingForm, fields, dragging){
    const devicesResource = computed(function(){
        const res = [];
        if(currentDay.value && bookings.value){
            const dayBookings = bookings.value[currentDay.value];
            if(dayBookings){
                for(const device of devices.value){
                    if(device.type == "device"){
                        if(hasKey(dayBookings, device.id)){
                            res.push(device)
                        }
                    }
                    else{
                        const children = [];
                        for(const gdevice of device.children){
                            if(hasKey(dayBookings, gdevice.id)){
                                children.push(gdevice);
                            }
                        }
                        if(children.length || hasKey(dayBookings, device.id)){
                            const grp = {...device, children};
                            res.push(grp);
                        }
                    }
                }
            }
        }
        return res;
    });

    const monthLabel = computed(function(){
        return date.formatDate(new Date(currentDay.value), "MMMM YYYY");
    });

    const experimentPrefilter = computed(function(){
        const proj = bookingData.value.project;
        if(proj && proj.value){
            return {project_id: proj.value};
        }
        return null;
    });

    function dateLimit(date){
        return date.replaceAll("/", "-") > bookingData.value.booked_from;
    }

    function monthDevices(timestamp){
        const res = [];
        if(!bookings.value){
            return res;
        }
        const evts = bookings.value[timestamp.date];
        if(evts){
            for(const did of Object.keys(evts)){
                const device = resourceMap.value[did];
                if(device){
                    const bookings = evts[did];
                    for(const booking of bookings){
                        const time = {
                            start: booking.date.getMonth() < timestamp.month - 1 || booking.date.getDate() < timestamp.day ? "00:00" : date.formatDate(booking.date, "HH:mm"),
                            end: booking.end.getMonth() > timestamp.month - 1 || booking.end.getDate() > timestamp.day ? "23:59" : date.formatDate(booking.end, "HH:mm"),
                        };

                        res.push({
                            device, booking, time, mine: booking.userid == window.USER.pk,
                        });
                    }
                }
            }
        }
        res.sort(keySort(x=>x.booking.date));
        return res;
    }

    function projectSort(options){
        options.sort(keySort(function(opt){
            const res = [opt.label.toLowerCase()];
            const myId = window.USER.pk;
            let involved = false;
            if(opt.object){
                for(const r of opt.object.roles){
                    if(r.user.pk == myId){
                        involved = true;
                        break;
                    }
                }
            }
            res.unshift(involved ? 0 : 1);
            return res;
        }))
        return options;
    }
    
    function dayOrd(date){
        return Math.floor((date.getDate() - 1) / 7) + 1;;
    }

    const period2label = computed(function(){
        const res = {};
        for(const [val, label] of bookingForm.value.fields.period.choices){
            res[val] = label;
        }
        return res;
    });

    function repPeriodLabel(val, dayVal){
        if(val.startsWith('monthly')){
            switch(val){
                case "monthly":
                    return `Monthly ${dayVal.getDate()}. day`;
                case "monthly_ord":
                    return `Monthly every ${dayOrd(dayVal)}. ${date.formatDate(dayVal, 'dddd')}`;
                case "monthly_last":
                    return `Monthly every last ${date.formatDate(dayVal, 'dddd')}`;
            }   
        }
        return period2label.value[val];
    }

    const periodOptions = computed(function(){
        const res = [];
        const dayVal = new Date(bookingData.value.booked_from);
        for(const opt of fields.period.options){
            if(opt.value.startsWith('monthly')){
                switch(opt.value){
                    case "monthly":
                        // res.push({...opt, label: `Monthly ${dayVal.getDate()}. day`});
                        res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
                        break;
                    case "monthly_ord":
                        const ord = dayOrd(dayVal);
                        if(ord < 5){
                            // res.push({...opt, label: `Monthly every ${ord}. ${date.formatDate(dayVal, 'dddd')}`});
                            res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
                        }
                        break;
                    case "monthly_last":
                        const dcheck = new Date(dayVal.getTime() + 7 * 24 * 60 * 60 * 1000);
                        if(dayVal.getMonth() != dcheck.getMonth()){
                            // res.push({...opt, label: `Monthly every last ${date.formatDate(dayVal, 'dddd')}`});
                            res.push({...opt, label: repPeriodLabel(opt.value, dayVal)});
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
        return bookingData.value?.booked_from;
    });

    watch(booked_from, function(val){
        if(
            bookingData.value?.period == "monthly_last"
            && periodOptions.value.filter(x=>x.value == "monthly_last").length == 0
        ){
            bookingData.value.period = "monthly_ord"
        }

        if(bookingData.value?.period == "monthly_ord" && dayOrd(new Date(val)) > 4){
            bookingData.value.period = "monthly_last";
        }
    });


    function durationTooltip(evt){
        if(evt.date.getDate() == evt.end.getDate()){
            return `${date.formatDate(evt.date, "HH:mm")} - ${date.formatDate(evt.end, "HH:mm")}`;
        }
        else{
            return `${evt.date.toLocaleString()} - ${evt.end.toLocaleString()}`;
        }
    }

    function repTooltip(evt){
        return `${repPeriodLabel(evt.period, evt.date)}${evt.repetitions ? ` ${evt.repetitions}x` : ''}`;
    }

    function getDayClass({scope}){
        return {
            droppable: dragging.value && scope.droppable,
        };
    }

    return {
        devicesResource,
        monthLabel,
        experimentPrefilter,
        dateLimit,
        monthDevices,
        projectSort,
        durationTooltip,
        repTooltip,
        periodOptions,
        getDayClass,
    }

}
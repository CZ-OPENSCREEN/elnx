import {computed, watch} from "vue";
import {date} from "quasar";

import {hasKey, keySort} from "/src/screenx/utils";


export function dayOrd(date){
    return Math.floor((date.getDate() - 1) / 7) + 1;;
}

export function parseMonthlyVals(val){
    const match = val.match(/^(eo)?monthly(?:_(.*))?$/);
    if(match){
        const [, eo, mod] = match;
        return [eo, mod];
    }
    return null;
}


export function periodLabel(form){

    function _repPeriodLabel(val, dayVal){
        const match = parseMonthlyVals(val);
        if(match){
            const [eo, mod] = match;
            switch(mod){
                case undefined:
                    return `${eo ? "Every other month" : "Mothly"} ${dayVal.getDate()}. day`;
                case "ord":
                    return `${eo ? "Every other month," : "Monthly every"} ${dayOrd(dayVal)}. ${date.formatDate(dayVal, 'dddd')}`;
                case "last":
                    return `${eo ? "Every other month, last" : "Monthly every last"} ${date.formatDate(dayVal, 'dddd')}`;
            }   
        }
        return null;
        // return period2label.value[val];
    }


    const period2label = computed(function(){
        const res = {};
        for(const [val, label] of form.value.fields.period.choices){
            res[val] = label;
        }
        return res;
    });

    return function repPeriodLabel(val, dayVal){
        const res = _repPeriodLabel(val, dayVal);
        return res || period2label.value[val];
    }
}

export default function(currentDay, bookings, resources, resourceMap, dragging, form){
    const dayResources = computed(function(){
        const res = [];
        if(currentDay.value && bookings.value){
            const dayBookings = bookings.value[currentDay.value];
            if(dayBookings){
                for(const resource of resources.value){
                    if(resource.children){
                        const children = [];
                        for(const gresource of resource.children){
                            if(hasKey(dayBookings, gresource.id)){
                                children.push(gresource);
                            }
                        }
                        if(children.length || hasKey(dayBookings, resource.id)){
                            const grp = {...resource, children};
                            res.push(grp);
                        }
                    }
                    else{
                        if(hasKey(dayBookings, resource.id)){
                            res.push(resource)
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

    // const experimentPrefilter = computed(function(){
    //     const proj = bookingData.value.project;
    //     if(proj && proj.value){
    //         return {project_id: proj.value};
    //     }
    //     return null;
    // });

    function dateLimit(date){
        return date.replaceAll("/", "-") > bookingData.value.booked_from;
    }

    function monthResources(timestamp){
        const res = [];
        if(!bookings.value){
            return res;
        }
        const evts = bookings.value[timestamp.date];
        if(evts){
            for(const did of Object.keys(evts)){
                const resource = resourceMap.value[did];
                if(resource){
                    const bookings = evts[did];
                    for(const booking of bookings){
                        const time = {
                            start: booking.date.getMonth() < timestamp.month - 1 || booking.date.getDate() < timestamp.day ? "00:00" : date.formatDate(booking.date, "HH:mm"),
                            end: booking.end.getMonth() > timestamp.month - 1 || booking.end.getDate() > timestamp.day ? "23:59" : date.formatDate(booking.end, "HH:mm"),
                        };

                        res.push({
                            resource, booking, time, mine: booking.userid == window.USER.pk,
                        });
                    }
                }
            }
        }
        res.sort(keySort(x=>x.booking.date));
        return res;
    }

    // function projectSort(options){
    //     options.sort(keySort(function(opt){
    //         const res = [opt.label.toLowerCase()];
    //         const myId = window.USER.pk;
    //         let involved = false;
    //         if(opt.object){
    //             for(const r of opt.object.roles){
    //                 if(r.user.pk == myId){
    //                     involved = true;
    //                     break;
    //                 }
    //             }
    //         }
    //         res.unshift(involved ? 0 : 1);
    //         return res;
    //     }))
    //     return options;
    // }
    
    // const period2label = computed(function(){
    //     const res = {};
    //     for(const [val, label] of bookingForm.value.fields.period.choices){
    //         res[val] = label;
    //     }
    //     return res;
    // });

    // function _repPeriodLabel(val, dayVal){
    //     const res = repPeriodLabel(val, dayVal);
    //     return res || period2label.value[val];
    // }

    // const periodOptions = computed(function(){
    //     const res = [];
    //     const dayVal = new Date(bookingData.value.booked_from);
    //     for(const opt of fields.period.options){
    //         const match = parseMonthlyVals(opt.value)
    //         if(match){
    //             const [eo, mod] = match;
    //             switch(mod){
    //                 case undefined:
    //                     res.push({...opt, label: _repPeriodLabel(opt.value, dayVal)});
    //                     break;
    //                 case "ord":
    //                     const ord = dayOrd(dayVal);
    //                     if(ord < 5){
    //                         res.push({...opt, label: _repPeriodLabel(opt.value, dayVal)});
    //                     }
    //                     break;
    //                 case "last":
    //                     const dcheck = new Date(dayVal.getTime() + 7 * 24 * 60 * 60 * 1000);
    //                     if(dayVal.getMonth() != dcheck.getMonth()){
    //                         res.push({...opt, label: _repPeriodLabel(opt.value, dayVal)});
    //                     }
    //                     break;
    //             }   
    //         }
    //         else{
    //             res.push(opt);
    //         }

    //     }
    //     return res;
    // });

    // const booked_from = computed(function(){
    //     return bookingData.value?.booked_from;
    // });

    // watch(booked_from, function(val){
    //     const match = parseMonthlyVals(bookingData.value?.period || "");
    //     if(match){
    //         const [eo, mod] = match;
    //         if(
    //             mod == "last"
    //             && periodOptions.value.filter(x=>x.value == `${eo}monthly_last`).length == 0
    //         ){
    //             bookingData.value.period = `${eo || ''}monthly_ord`
    //         }

    //         if(mod == "ord" && dayOrd(new Date(val)) > 4){
    //             bookingData.value.period = `${eo || ''}monthly_last`;
    //         }
    //     }
    // });

    const plabel = periodLabel(form);


    function durationTooltip(evt){
        let sameDay = true;
        for(const m of ["Day", "Date", "FullYear"]){
            const methodName = `get${m}`;
            if(evt.date[methodName]() != evt.end[methodName]()){
                sameDay = false;
                break;
            }
        }
        if(sameDay){
            return `${date.formatDate(evt.date, "HH:mm")} - ${date.formatDate(evt.end, "HH:mm")}`;
        }
        else{
            return `${evt.date.toLocaleString()} - ${evt.end.toLocaleString()}`;
        }
    }

    function repTooltip(evt){
        return `${plabel(evt.period, evt.date)}${evt.repetitions ? ` ${evt.repetitions}x` : ''}`;
    }

    function getDayClass({scope}){
        return {
            droppable: dragging.value && scope.droppable,
        };
    }

    return {
        dayResources,
        monthLabel,
        // experimentPrefilter,
        // dateLimit,
        monthResources,
        // projectSort,
        durationTooltip,
        repTooltip,
        // periodOptions,
        getDayClass,
    }

}

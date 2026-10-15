import {computed, inject} from "vue";
import {date} from "quasar";

import {hasKey, keySort} from "@screenx/core/utils.js";

import {getStackMap, ddfmt, getWeeks} from "./composables_booking";


export function dayOrd(date){
    return Math.floor((date.getDate() - 1) / 7) + 1;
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

export default function(currentDay, bookings, bookingsWeek, resources, resourceMap, dragging, form, bookingColor, filter){
    const multidayBookings = computed(function(){
        const res = new Set();
        for(const day of Object.keys(bookingsWeek.value)){
            for(const {booking} of bookingsWeek.value[day]){
                res.add(booking.id);
            }
        }
        return res;
    });

    const id2booking = computed(function(){
        const res = {};
        for(const day of Object.keys(bookings.value)){
            const resources = bookings.value[day];
            for(const bkgs of Object.values(resources)){
                for(const booking of bkgs){
                    res[booking.id] = booking;
                }
            }
        }
        return res;
    });

    function roundedRange(evt, isoFormat=false){
        let start, end;
        if(evt.whole_day){
            if(isoFormat){
                return [evt.date, evt.end];
            }
            start = new Date(`${evt.date} 00:00`);
            end = new Date(`${evt.end} 00:00`);
        }
        else{
            start = date.startOfDate(evt.date, 'day');
            end = date.startOfDate(evt.end, 'day');
            if(date.formatDate(evt.end, "HH:mm") == "00:00"){
                end = date.subtractFromDate(end, {days: 1});
            }
        }
        if(isoFormat){
            return [date.formatDate(start, ddfmt), date.formatDate(end, ddfmt)];
        }
        else{
            return [start, end];
        }
    }

    function getStackMapWeek(week){
        const evts = [];
        for(const {booking} of bookingsWeek.value[week] || []){
            // if(booking.rejected && !showRejected.value){
            if(!filter(booking)){
                continue;
            }
            // WHOLE DAY 2 TIME CONVERSION
            // const [date, end] = roundedRange(booking, true);
            // evts.push({
            //     date, end, id: booking.id, whole_day: true,
            // });
            evts.push({
                date: booking.date, end: booking.end, id: booking.id, whole_day: booking.whole_day,
            });
        }
        evts.sort(keySort(x=>x.date));
        return getStackMap(evts);
    }

    const stackMap = computed(function(){

        const res = {};
        const weeks = getWeeks(currentDay.value);
        for(let i=0; i<weeks.length - 1; i++){
            const week = date.formatDate(weeks[i], ddfmt);
            const sm = getStackMapWeek(week);
            res[week] = sm;
            for(let j=1; j<7; j++){
                const next = date.addToDate(new Date(`${week} 00:00`), {days: j});
                res[date.formatDate(next, ddfmt)] = sm;
            }
        }
        return res;
    });

    const day2bookingIds = computed(function(){
        const res = {};
        for(const mdb of multidayBookings.value){
            const evt = id2booking.value[mdb];
            const [start, end] = roundedRange(evt);
            const diff = date.getDateDiff(end, start, "days");
            // let i = 0
            for(let i=0; i<=diff; i++){
                const d = date.addToDate(start, {days: i});
                const key = date.formatDate(d, ddfmt);
                if(!hasKey(res, key)){
                    res[key] = [];
                }
                res[key].push(evt.id);
            }
        }
        return res;
    });

    function dayPadding(day){
        const stacks = [];
        const bookingIds = new Set(day2bookingIds.value[day]);
        const sm = stackMap.value[day];
        for(const bid of Object.keys(sm)){
            if(bookingIds.has(parseInt(bid))){
                stacks.push(sm[bid]);
            }
        }
        if(stacks.length){
            return Math.max(...stacks) + 1;
        }
        return 0;
    }

    const dayResources = computed(function(){
        const res = [];
        if(resources.value === false){
            return res;
        }
        if(currentDay.value && bookings.value){
            const dayBookings = {};
            const dbs = bookings.value[currentDay.value];
            if(dbs){
                for(const rid of Object.keys(dbs)){
                    // const bs = dbs[rid].filter(b=>!b.rejected || showRejected.value);
                    const bs = dbs[rid].filter(filter);
                    if(bs.length){
                        dayBookings[rid] = bs;
                    }
                }
            }
            if(Object.keys(dayBookings).length){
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

    // function dateLimit(date){
    //     return date.replaceAll("/", "-") > bookingData.value.booked_from;
    // }

    const user = inject("user");

    function monthDayResources(timestamp){
        const res = [];
        if(!bookings.value){
            return res;
        }
        const evts = bookings.value[timestamp.date];
        if(evts){
            for(const rid of Object.keys(evts)){
                const resource = resourceMap.value[rid];
                if(resource || resources.value === false){
                    const bookings = evts[rid];
                    for(const booking of bookings){
                        if(multidayBookings.value.has(booking.id)){
                            continue;
                        }
                        // if(booking.rejected && !showRejected.value){
                        if(!filter(booking)){
                            continue;
                        }
                        let time = null;
                        if(!booking.whole_day){
                            time = {
                                start: booking.date.getMonth() < timestamp.month - 1 || booking.date.getDate() < timestamp.day ? "00:00" : date.formatDate(booking.date, "HH:mm"),
                                end: booking.end.getMonth() > timestamp.month - 1 || booking.end.getDate() > timestamp.day ? "23:59" : date.formatDate(booking.end, "HH:mm"),
                            };
                        }
                        res.push({
                            resource, booking, time, mine: booking.user == user.pk, color: bookingColor(booking),
                        });
                    }
                }
            }
        }
        res.sort(keySort(x=>x.booking.date));
        return res;
    }

    function monthWeekResources(week){
        const w = week[0].date;
        const bookings = bookingsWeek.value[w];
        if(Object.keys(resourceMap.value).length == 0 && resources.value !== false){
            return [];
        }
        if(bookings){
            const res = [];
            for(const b of bookings){
                // if(b.booking.rejected && !showRejected.value){
                if(!filter(b.booking)){
                    continue;
                }
                const stack = stackMap.value[w][b.booking.id];
                const color = bookingColor(b.booking);
                const props = {color};
                if(b.prev){
                    props.icon = "sym_o_chevron_left";
                }
                if(b.next){
                    props["icon-right"] = "sym_o_chevron_right";
                }
                res.push({
                    style: {
                        left: `${b.start * 100}%`,
                        width: `${b.duration * 100}%`,
                        top: `${stack * 17}px`
                    },
                    resource: resources.value === false ? null : resourceMap.value[b.booking.resource],
                    props, color,
                    booking: b.booking, mine: b.booking.user == user.pk,
                    
                });
            }
            return res;
        }
        return [];
        // console.log(week, weekdays);
    }

    const plabel = periodLabel(form);

    function durationTooltip(evt){
        if(evt.whole_day){
            if(evt.date == evt.end){
                return evt.date;
            }
            else{
                return `${evt.date} - ${evt.end}`;
            }
        }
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
            const res = [];
            for(const d of [evt.date, evt.end]){
                res.push(`${d.toLocaleDateString()} ${date.formatDate(d, "HH:mm")}`);
            }
            return res.join(" - ");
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
        monthDayResources,
        durationTooltip,
        repTooltip,
        getDayClass,
        monthWeekResources,
        dayPadding,
    }

}

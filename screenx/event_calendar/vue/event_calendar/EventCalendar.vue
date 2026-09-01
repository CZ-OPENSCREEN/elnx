<template>
    <div>
        <booking-calendar ref="calendar"
            :permissions="permissions" focus-outside
            :export-exclude="['resource']" :mine-filter="mineFilter"
            v-bind="$attrs"
        >
            <template #topRight>
                <q-btn icon="fa fa-download" class="fa-rotate-180" color="primary" flat>
                    <q-tooltip>Import from .ICS</q-tooltip>
                    <input type="file" accept=".ics,text/calendar" class="cursor-pointer"
                        style="position: absolute;top: 0;left: 0; width: 100%; height: 100%; opacity: 0; z-index: 20;"
                        @change="icsFileChanged"
                    >
                </q-btn>
            </template>
            <template #bookingForm="props">
                <booking-form v-bind="props" :time-toggle="null" @mounted="mounted" :auto-edit="false">
                    <template #afterTime="{fields, readonly, data}">
                        <model-autocomplete v-bind="fields.room" :prefilter="{bookable: true}" />
                        <div class="q-my-md">
                            <div><q-icon name="fa fa-bell" /><strong>Reminders:</strong></div>
                            <input type="hidden" name="reminders" :value="serializeReminders(data.whole_day)">
                            <q-list>
                                <q-item v-for="(r, idx) in (data.whole_day ? remindersWD : remindersT)">
                                    <q-item-section>
                                        <div class="flex items-center">
                                            <q-select :readonly="r.readonly || readonly" dense style="min-width: 70px;" :options="forOpts" label="For" v-model="r.reminderFor" />
                                            <q-input :readonly="r.readonly" dense type="number" v-model.number="r.amount" min="0" style="max-width: 70px;" />
                                            <q-select :readonly="r.readonly" dense :options="data.whole_day ? unitWdOpts : unitOpts" v-model="r.unit" />
                                            <template v-if="data.whole_day">
                                                <span class="q-mx-sm">at</span>
                                                <q-input :readonly="r.readonly" style="max-width: 100px;" dense label="Time" v-model="r.amount_time" v-if="data.whole_day">
                                                    <template #append>
                                                        <q-btn icon="fa fa-clock" flat>
                                                            <q-popup-proxy>
                                                                <q-time format24h v-model="r.amount_time"></q-time>
                                                            </q-popup-proxy>
                                                        </q-btn>
                                                    </template>
                                                </q-input>
                                            </template>
                                        </div>
                                    </q-item-section>
                                    <q-item-section side v-if="!r.readonly">
                                        <q-btn icon="fa fa-times" flat @click="delReminder(data.whole_day, idx)"></q-btn>
                                    </q-item-section>
                                </q-item>
                            </q-list>
                            <div  >
                                
                            </div>
                            <div class="flex justify-between">
                                
                                <q-btn class="q-mt-md" color="primary" label="Add reminder" @click="addReminder(data.whole_day, readonly)" />
                                <q-btn v-if="readonly" class="q-mt-md" color="accent" label="Save reminders" @click="saveReminders(data.whole_day, props.booking.id)" />
                            </div>
                        </div>
                        <q-input class="q-mb-md" v-if="!fields.url.readonly" v-bind="fields.url" />
                        <a :href="fields.url.modelValue" v-else-if="fields.url.modelValue">{{fields.url.modelValue}}</a>
                        <div v-if="readonly" class="q-mt-sm" style="contain: content;">
                            <div><strong>{{fields.description.label}}:</strong></div>
                            <div v-html="fields.description.modelValue"></div>
                        </div>
                        <tiny-mce v-else
                            :name="fields.description.name" :model-value="fields.description.modelValue"
                            @update:model-value="fields.description['onUpdate:modelValue']($event)"
                        />

                        <model-autocomplete
                            v-bind="fields.users"
                        />

                        <model-autocomplete
                            v-bind="fields.groups" :prefilter="groupPrefilter"
                        />
                    </template>
                </booking-form>
            </template>

            <template #day="{event, bookingTypes}">
                {{bookingTypes[event.type].name}} {{event.label}}
                <template v-if="!event.whole_day">{{formatTime(event.date)}}</template>
            </template>

            
        </booking-calendar>
        <q-dialog :model-value="icsImport.length > 0" @hide="icsImport.value = []">
            <q-card>
                <dialog-header>Events in file {{icsFilename}}</dialog-header>
                <q-card-section>
                    <q-list>
                        <q-item v-for="i in icsImport" clickable @click="addEvent(i)">
                            <q-item-section>
                                <q-item-label>{{i.label}}</q-item-label>
                                <q-item-label caption>
                                    from {{(new Date(i.booked_from)).toLocaleString()}}, {{i.duration}} hour(s)
                                </q-item-label>
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<script>
    import axios from "axios";
    import {ref, inject, toRefs} from "vue";
    import {escapeHtml} from "@vue/shared"
    import {Cookies, Notify, date} from "quasar";

    import BookingCalendar from "@screenx/sxbooking/BookingCalendar.vue";
    import BookingForm from "@screenx/sxbooking/BookingForm.vue";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import {urls} from "@screenx/core/utils.js";
    import TinyMce from "./TinyMce.vue";
    import {dfmt} from "@screenx/sxbooking/composables_booking.js";

    export default {
        props: ["permissions"],
        components: {BookingCalendar, BookingForm, TinyMce, ModelAutocomplete, DialogHeader},
        setup(props){

            const {permissions} = toRefs(props);

            function formatTime(d){
                const date = new Date(d);
                return date.toLocaleTimeString().split(":").slice(0, 2).join(":");
            }
            const user = inject("user");
            const ugs = new Set(user.groups.map(g=>g.id));

            const mineFilter = {
                init: true,
                filter(booking, user){
                    for(const g of booking.groups){
                        if(ugs.has(g)){
                            return true;
                        }
                    }
                    return (new Set([booking.user, ...booking.users])).has(user.pk);
                }
            };


            const remindersT = ref([]);
            const remindersWD = ref([]);

            function mapOpts(opt){
                const res = {};
                for(const o of opt.value){
                    res[o.value] = o;
                }
                return res;
            }

            const forOpts = ref([{label: "All", value: "all"}, {label: "Me", value: "me"}]);
            const unitOpts = ref([{label: "Minutes", value: "minutes"}, {label: "Hours", value: "hours"}, {label: "Days", value: "days"}]);
            const unitWdOpts = ref([{label: "Days", value: "days"}]);
            const forMap = mapOpts(forOpts);
            const unitMap = mapOpts(unitOpts);

            function addReminder(wd, ro){
                const row = {};
                row.reminderFor = forOpts.value[ro ? 1 : 0];
                if(wd){
                    row.amount = 1;
                    row.unit = unitMap["days"];
                    row.amount_time = "09:00";
                    remindersWD.value.push(row);
                }
                else{
                    row.amount = 10;
                    row.unit = unitMap["minutes"];
                    remindersT.value.push(row);
                }
            }

            function delReminder(wd, idx){
                (wd ? remindersWD : remindersT).value.splice(idx, 1);
            }

            async function mounted(booking){
                remindersT.value = [];
                remindersWD.value = [];
                if(booking){
                    const res = (await axios.get(await urls("event-calendar:reminder", [booking.id]))).data;
                    const rems = [];
                    const ro = user.pk != booking.user && !permissions.value.modify_others;
                    for(const {amount, amount_time, id, unit, reminder_for} of res.reminders){
                        const reminderFor = forMap[reminder_for];
                        const mr = {
                            id, amount, unit: unitMap[unit], reminderFor, amount_time,
                            readonly: ro && reminder_for == "all",
                        };

                        rems.push(mr);
                    }
                    if(booking.whole_day){
                        remindersWD.value = rems;
                    }
                    else{
                        remindersT.value = rems;
                    }
                }
                else{
                    addReminder(false, false);
                }
            }

            function serializeReminders(wd){
                const res = [];
                for(const r of (wd ? remindersWD : remindersT).value){
                    const row = {};
                    for(const key of Object.keys(r)){
                        let val = r[key];
                        if(val.constructor === Object){
                            val = val.value;
                        }
                        row[key] = val;
                    }
                    res.push(row);
                }
                return JSON.stringify(res);
            }

            async function saveReminders(wd, id){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("reminders", serializeReminders(wd));
                await axios.post(await urls("event-calendar:reminder", [id]), fd);
                Notify.create({
                    message: "Reminders saved",
                    type: "positive",
                })
            }

            const groupPrefilter = {pk__in: user.groups.map(g=>g.id)}

            const calendar = ref(null);
            function addEvent(data){
                try{
                    const d = new Date(data.date);
                    calendar.value.currentDay = (new Date(data.date)).toISOString().split("T")[0];
                    data.booked_from = date.formatDate(d, dfmt);
                }
                catch(e){
                }
                calendar.value.bookingData = data;
            }

            const icsImport = ref([]);
            const icsFilename = ref("");
            async function icsFileChanged(evt){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                const f = evt.target.files[0]
                fd.set("calendar", f);
                icsFilename.value = f.name;
                const res = (await axios.post(await urls("event-calendar:ics"), fd)).data;
                if(res.status){
                    const events = res.events;
                    if(events.length == 0){
                        Notify.create({
                            message: "No events found",
                            type: "info",
                        })
                    }
                    if(res.warnings?.length){
                        Notify.create({
                            message: res.warnings.map(escapeHtml).join("<br />"),
                            type: "warning",
                            html: true
                        })
                    }
                    evt.target.value = null;
                    if(events.length == 1){
                        addEvent(events[0]);
                    }
                    else{
                        icsImport.value = events;
                    }
                }
                else{
                    Notify.create({
                        message: res.error,
                        type: "negative",
                    })
                }
            }


            return {
                formatTime, mineFilter, mounted, addReminder, remindersT, remindersWD, groupPrefilter,
                forOpts, unitOpts, unitWdOpts, delReminder, serializeReminders, saveReminders, icsFileChanged,
                calendar, addEvent, icsImport, icsFilename
            }
        }
    }
</script>

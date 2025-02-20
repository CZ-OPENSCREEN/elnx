<template>
    <booking-calendar focus-outside :booking-types="bookingTypes" :export-exclude="['resource']" :mine-filter="mineFilter">
        <template #bookingForm="props">
            <booking-form no-repeat v-bind="props" :time-toggle="null" @mounted="mounted">
                <template #afterTime="{fields, readonly, data}">
                    <div class="q-my-md">
                        <div><q-icon name="fa fa-bell" /><strong>Reminders:</strong></div>
                        <q-list>
                            <q-item v-for="(r, idx) in (data.whole_day ? remindersWD : remindersT)">
                                <q-item-section>
                                    <div class="flex items-center">
                                        <q-select dense style="min-width: 70px;" v-if="!readonly" :options="forOpts" label="For" v-model="r.for" />
                                        <q-input dense type="number" v-model.number="r.ammount" min="0" style="max-width: 70px;" />
                                        <q-select dense :options="data.whole_day ? unitWdOpts : unitOpts" v-model="r.unit" />
                                        <template v-if="data.whole_day">
                                            <span class="q-mx-sm">at</span>
                                            <q-input style="max-width: 100px;" dense label="Time" v-model="r.unit_time" v-if="data.whole_day">
                                                <template #append>
                                                    <q-btn icon="fa fa-clock" flat>
                                                        <q-popup-proxy>
                                                            <q-time format24h v-model="r.unit_time"></q-time>
                                                        </q-popup-proxy>
                                                    </q-btn>
                                                </template>
                                            </q-input>
                                        </template>
                                    </div>
                                </q-item-section>
                                <q-item-section side>
                                    <q-btn icon="fa fa-times" flat @click="delReminder(data.whole_day, idx)"></q-btn>
                                </q-item-section>
                            </q-item>
                        </q-list>
                        <div  >
                            
                        </div>
                        <q-btn class="q-mt-md" color="primary" label="Add  reminder" @click="addReminder(data.whole_day, readonly)" />
                    </div>
                    <div v-if="readonly" class="q-mt-sm">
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
                </template>
            </booking-form>
        </template>

        <template #day="{event, bookingTypes}">
            {{bookingTypes[event.type].name}} {{event.label}}
            <template v-if="!event.whole_day">{{formatTime(event.date)}}</template>
        </template>
        
    </booking-calendar>
</template>

<script>
    import axios from "axios";
    import {ref} from "vue";

    import BookingCalendar from "@screenx/sxbooking/BookingCalendar";
    import BookingForm from "@screenx/sxbooking/BookingForm";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import {urls} from "@screenx/core/utils";
    import TinyMce from "./TinyMce";

    export default {
        props: ["bookingTypes"],
        components: {BookingCalendar, BookingForm, TinyMce, ModelAutocomplete},
        setup(){
            function formatTime(d){
                const date = new Date(d);
                return date.toLocaleTimeString().split(":").slice(0, 2).join(":");
            }

            const mineFilter = {
                init: true,
                filter(booking, user){
                    return (new Set([booking.user, ...booking.users])).has(user.pk);
                }
            };

            const remindersT = ref([]);
            const remindersWD = ref([]);

            const forOpts = ref([{label: "All", value: "all"}, {label: "Me", value: "me"}]);
            const unitOpts = ref([{label: "Minutes", value: "minutes"}, {label: "Hours", value: "hors"}, {label: "Days", value: "days"}]);
            const unitWdOpts = ref([{label: "Days", value: "days"}]);

            function addReminder(wd, ro){
                const row = {};
                if(!ro){
                    row.for = forOpts.value[0];
                }
                if(wd){
                    row.ammount = 1;
                    row.unit = "days"
                    row.unit_time = "09:00"
                    remindersWD.value.push(row);
                }
                else{
                    row.ammount = 10;
                    row.unit = "minutes";
                    remindersT.value.push(row);
                }
            }

            function delReminder(wd, idx){
                (wd ? remindersWD : remindersT).value.splice(idx, 1);
            }

            async function mounted(booking){
                if(booking){
                    const res = axios.get(await urls("event-calendar:reminder", [booking.id]));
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
                            val = va.value;
                        }
                        row[key] = val;
                    }
                    res.push(row);
                }
                return res;
            }

            return {
                formatTime, mineFilter, mounted, addReminder, remindersT, remindersWD,
                forOpts, unitOpts, unitWdOpts, delReminder
            }
        }
    }
</script>
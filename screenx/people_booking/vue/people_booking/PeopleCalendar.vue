<template>
    <booking-calendar
        :booking-types="bookingTypes" :permissions="permissions" @resources="getPeople"
        :filter="eventFilter" :booking-color="bookingColor" :export-extra-columns="exportExtraCols"
    >
        <template #bookingForm="props">
            <booking-form v-bind="props" :time-toggle="false" :permissions="perms(props.booking)">
                <template #bookingObject="{fields}">
                    <model-autocomplete
                        :prefilter="peoplePrefilter" v-bind="fields.resource" ref="resource"
                        :on-update:model-value="clearProject(fields, props.booking)" :readonly="props.booking !== null"
                    >
                        <template v-if="props.booking === null" #after>
                            <q-btn label="Myself" @click="setMyself(fields)" color="primary"></q-btn>
                        </template>
                    </model-autocomplete>
                    <q-select v-bind="fields.subject"></q-select>
                    <!-- <model-autocomplete :prefilter="projectPrefilter(fields)" :disable="!fields.resource.modelValue.value" v-bind="fields.project" /> -->
                    <model-autocomplete :disable="!fields.resource.modelValue?.value" v-bind="fields.project" />
                </template>
                <template #type="{fields}">
                    <input type="hidden" :name="fields.type.name" :value="typeValue(fields, props.booking)" />
                </template>
                <template #afterTime="{fields}">
                    <q-input type="textarea" v-bind="fields.note" />
                </template>
                <template #actions="{cancelEvent}" v-if="myConfirmedBooking(props.booking)">
                    <q-btn color="secondary" label="Cancel booking" icon="sym_o_close" @click="cancelEvent"></q-btn>
                </template>
            </booking-form>
        </template>
        <template #day="{event, resource, durationLabel}">
            {{dayLabel(event, resource)}} {{durationLabel(event)}}
            <q-tooltip>
                {{dayTooltip(event, resource)}} {{durationLabel(event)}}
                
            </q-tooltip>
        </template>
        <template #resource="{event, durationLabel}">
            {{event.project_name}} {{event.subject_label}} {{durationLabel(event)}}
            <q-tooltip>
                {{event.project_name || 'no project'}}<br>
                {{event.subject_label}}<br>
                {{durationLabel(event)}}
            </q-tooltip>
        </template>
        <template #resourceNarrow="{event, durationLabel}">
            {{event.project_name}} {{event.subject_label}} {{durationLabel(event)}}
        </template>
        <template #topRight>
            <q-btn flat icon="sym_o_filter_alt">
                <q-menu>
                    <q-card>
                        <q-card-section>
                            <q-input dense placeholder="Filter users..." v-model="peopleFilterValue" clearable>
                                <template #append>
                                    <q-icon name="sym_o_search"></q-icon>
                                </template>
                            </q-input>
                        </q-card-section>
                        <q-card-section horizontal class="q-gutter-x-md">
                            <div v-for="pgs in peopleGroupsFitered" :key="pgs.id">
                                <div class="nowrap">
                                    <q-btn @click="usersFilterAll(pgs.id, true)" dense flat icon="sym_o_check_box">
                                        <q-tooltip>Select all</q-tooltip>
                                    </q-btn>
                                    <q-btn @click="usersFilterAll(pgs.id, false)" dense flat icon="sym_o_check_box_outline_blank">
                                        <q-tooltip>Select none</q-tooltip>
                                    </q-btn>
                                    <span class="group-hedaer">{{pgs.label}}</span>
                                </div>
                                <div>
                                    <div v-for="p in pgs.people" :key="p.id">
                                        <q-checkbox
                                            :label="p.label" :model-value="filteredUsers.has(p.id)"
                                            @update:model-value="updateFilteredUser(p.id)"
                                        />
                                    </div>
                                </div>
                            </div>
                        </q-card-section>
                    </q-card>
                </q-menu>
            </q-btn>
        </template>


        <!-- <template #day="{event, bookingTypes}">
            {{event.userLabel}}: {{bookingTypes[event.type].name}}
        </template>

        <template #resource="{event, bookingTypes, durationLabel}">
            {{bookingTypes[event.type].label}} {{durationLabel(event)}}
        </template> -->
    </booking-calendar>
</template>

<style>
    .group-hedaer{
        font-weight: bold;
        font-size: 1.3em;
    }
</style>

<script>
    import {ref, nextTick, toRefs, computed, inject} from "vue";
    import axios from "axios";
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar.vue";
    import {keySort} from "@screenx/core/utils.js";
    import BookingForm from "@screenx/sxbooking/BookingForm.vue";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";
    import {urls} from "@screenx/core/utils.js";


    export default {
        props: ["bookingTypes", "permissions", "bookingColors"],
        components: {BookingCalendar, BookingForm, ModelAutocomplete},
        setup(props){
            const {permissions, bookingColors} = toRefs(props);
            const resource = ref(null);
            const user = inject("user");

            async function setMyself(fields){
                fields.resource["onUpdate:modelValue"](user.pk);
                await nextTick();
                resource.value.mapValue();
            }

            function typeValue(fields, booking){
                if(booking){
                    return booking.type;
                }
                const val = fields.resource.modelValue?.value == user.pk ? "booking" : "request";
                for(const ch of fields.type.options){
                    if(ch.value == val){
                        fields.type["onUpdate:modelValue"](ch.value);
                        return ch.value;
                    }
                }
            }

            const peoplePrefilter = ref({});
            urls("people-prefilter").then(async function(u){
                peoplePrefilter.value.pk__in = (await axios.get(u)).data.result;
            });


            function projectPrefilter(fields){
                const res = fields.resource.modelValue.value;
                if(res){
                    return {
                        projectrole__user__in: [res],
                    }
                }
                return null;
            }

            function clearProject(fields, booking){
                return function(val){
                    fields.resource["onUpdate:modelValue"](val);
                    if(!booking){
                        const proj = fields.project;
                        proj["onUpdate:modelValue"](proj.optionsExtend[0]);
                    }
                }
            }

            function perms(booking){
                const ret = {
                    ...permissions.value,
                };
                if(booking){
                    const iAmResource = booking.resource == user.pk;
                    const mine = booking.user == user.pk;
                    ret.approve = iAmResource;
                    ret.modify_others = iAmResource;
                    if(booking.type == "booking"){
                        ret.book = iAmResource;
                    }
                    else{
                        ret.modify_request = iAmResource || mine;
                    }
                }
                return ret;
            }

            function myConfirmedBooking(booking){
                if(booking){
                    return booking.user == user.pk && booking.type == "booking" && booking.resource != user.pk;
                }
                return false;
            }

            const people = ref([]);
            const peopleFilterValue = ref("");

            function getPeople(ppl){
                people.value = ppl;
            }

            const peopleGroups = computed(function(){
                const grps = [];
                const ppl = [...people.value];
                ppl.sort(keySort(u=>u.label));
                for(const ug of user.groups){
                    const grp = {label: ug.name, id: ug.id, people: []};
                    for(const p of ppl){
                        if(p.groups.includes(ug.id)){
                            grp.people.push(p);
                        }
                    }
                    grps.push(grp);
                }
                return grps;
            });

            const peopleGroupsFitered = computed(function(){
                const res = [];
                for(const {label, id, people} of peopleGroups.value){
                    res.push({
                        label, id,
                        people: peopleFilterValue.value?.trim() ? people.filter(function(u){
                            return u.label.toLowerCase().includes(peopleFilterValue.value.toLowerCase());
                        }) : people,
                    })
                }
                return res;
            });

            const filteredUsers = ref(new Set([user.pk]));
            function updateFilteredUser(val){
                if(filteredUsers.value.has(val)){
                    filteredUsers.value.delete(val);
                }
                else{
                    filteredUsers.value.add(val);
                }
            }

            function usersFilterAll(grp, val){
                for(const pg of peopleGroups.value){
                    if(pg.id == grp){
                        for(const p of pg.people){
                            if(val){
                                filteredUsers.value.add(p.id);
                            }
                            else{
                                filteredUsers.value.delete(p.id);
                            }
                        }
                        return;
                    }
                }
            }

            function eventFilter(evt){
                return filteredUsers.value.has(evt.user);
            }

            function initials(name){
                const r = [];
                for(const n of name.split(/ +/)){
                    r.push(n[0]);
                }
                return r.join("").toUpperCase();
            }

            function dayLabel(evt, res){
                const self = evt.user == res.id;
                return `${initials(evt.userLabel)} ${evt.subject_label || ''}${self ? '' : ` with ${initials(res.label)}`}`;
            }

            function dayTooltip(evt, res){
                const self = evt.user == res.id;
                return `${evt.userLabel} ${evt.subject_label || ''}${self ? '' : ` with ${res.label}`}
                ${evt.project_name ? ` for ${evt.project_name}` : ''}`;
            }

            function bookingColor(booking){
                return bookingColors.value ? bookingColors.value[booking.subject_label] : null;
            }

            const exportExtraCols = ref([
                 {name: "project", label: "Project", field: "project_name"},
                 {name: "subject", label: "Subject", field: "subject_label"}
            ]);

            return {
                setMyself, resource, typeValue, peoplePrefilter, projectPrefilter, clearProject, perms, myConfirmedBooking,
                getPeople, peopleGroups, peopleGroupsFitered, filteredUsers, updateFilteredUser, usersFilterAll, eventFilter, dayLabel, dayTooltip,
                bookingColor, peopleFilterValue, exportExtraCols
            }
        }
    }
</script>
<template>
    <booking-calendar :booking-types="bookingTypes" :permissions="permissions">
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
                    <q-btn color="secondary" label="Cancel booking" icon="fa fa-times" @click="cancelEvent"></q-btn>
                </template>
            </booking-form>
        </template>
        <template #resource="{event, durationLabel}">
            {{event.project_name}} {{event.subject_label}} {{durationLabel(event)}}
            <q-tooltip>
                {{event.project_name || 'no experiment'}}<br>
                {{event.subject_label}}<br>
                {{durationLabel(event)}}
            </q-tooltip>
        </template>
        <template #resourceNarrow="{event, durationLabel}">
            {{event.project_name}} {{event.subject_label}} {{durationLabel(event)}}
        </template>


        <!-- <template #day="{event, bookingTypes}">
            {{event.userLabel}}: {{bookingTypes[event.type].name}}
        </template>

        <template #resource="{event, bookingTypes, durationLabel}">
            {{bookingTypes[event.type].label}} {{durationLabel(event)}}
        </template> -->
    </booking-calendar>
</template>

<script>
    import {ref, nextTick, toRefs, inject} from "vue";
    import axios from "axios";
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar";
    import BookingForm from "@screenx/sxbooking/BookingForm";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import {urls} from "@screenx/core/utils";


    export default {
        props: ["bookingTypes", "permissions"],
        components: {BookingCalendar, BookingForm, ModelAutocomplete},
        setup(props){
            const {permissions} = toRefs(props);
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

            return {
                setMyself, resource, typeValue, peoplePrefilter, projectPrefilter, clearProject, perms, myConfirmedBooking
            }
        }
    }
</script>
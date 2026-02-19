<template>
    <booking-calendar :booking-types="bookingTypes" :export-exclude="['resource']">
        <template #bookingForm="props">
            <booking-form v-bind="props" :time-toggle="null">
                <template #bookingObject="{fields}">
                    <input type="hidden" v-bind="fields.resource">
                </template>
                <template #afterType="{data, fields}">
                    <q-select v-if="bookingTypes[data.type].type == 'request'" v-bind="fields.request_for"></q-select>
                </template>
                <template #afterTime="{fields}">
                    <q-input type="textarea" v-bind="fields.note" />
                </template>
            </booking-form>
        </template>

        <template #day="{event, bookingTypes}">
            {{event.userLabel}}: {{bookingTypes[event.type].name}}
        </template>

        <template #resource="{event, bookingTypes, durationLabel}">
            {{bookingTypes[event.type].label}} {{durationLabel(event)}}
        </template>

        <template #resourceNarrow="{durationLabel, event, bookingTypes}">
            {{bookingTypes[event.type].label}} {{event.label}} {{durationLabel(event)}}
        </template>
    </booking-calendar>
</template>

<script>
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar.vue";
    import BookingForm from "@screenx/sxbooking/BookingForm.vue";

    export default {
        props: ["bookingTypes"],
        components: {BookingCalendar, BookingForm},
    }
</script>
<template>
    <booking-calendar v-bind="$attrs">
        <template #bookingForm="props">
            <booking-form v-bind="props" :time-toggle="null">
                <template #bookingObject="{fields}">
                    <input type="hidden" v-bind="fields.resource">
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
    </booking-calendar>
</template>

<script>
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar";
    import BookingForm from "@screenx/sxbooking/BookingForm";

    export default {
        components: {BookingCalendar, BookingForm},
    }
</script>
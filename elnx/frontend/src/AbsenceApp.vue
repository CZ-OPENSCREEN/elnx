<template>
    <elnx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <absence-calendar v-bind="$attrs"></absence-calendar>
        </template>
    </elnx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch";
    import ElnxTemplate from "./ElnxTemplate";
    import AbsenceCalendar from "@screenx/absence/AbsenceCalendar";

    export default {
        props: ["calendars"],
        components: {ElnxTemplate, AbsenceCalendar, BookingSwitch},
    }
</script>
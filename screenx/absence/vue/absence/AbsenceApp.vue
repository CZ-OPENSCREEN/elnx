<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <absence-calendar v-bind="$attrs"></absence-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch.vue";
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    import AbsenceCalendar from "./AbsenceCalendar.vue";

    export default {
        props: ["calendars"],
        components: {
            // ScreenxTemplate,
            AbsenceCalendar, BookingSwitch
        },
    }
</script>
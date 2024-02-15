<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <room-booking-calendar v-bind="$attrs"></room-booking-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch";
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import RoomBookingCalendar from "./RoomBookingCalendar";

    export default {
        props: ["calendars", "user", "navigation"],
        components: {
            // ScreenxTemplate,
            RoomBookingCalendar, BookingSwitch
        },
    }
</script>
<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <people-calendar v-bind="$attrs"></people-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch";
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import PeopleCalendar from "./PeopleCalendar";

    export default {
        props: ["calendars", "user", "navigation"],
        components: {
            // ScreenxTemplate,
            PeopleCalendar, BookingSwitch
        },
    }
</script>
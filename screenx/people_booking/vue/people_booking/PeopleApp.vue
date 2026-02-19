<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <people-calendar v-bind="$attrs"></people-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch.vue";
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    import PeopleCalendar from "./PeopleCalendar.vue";

    export default {
        props: ["calendars", "user", "navigation"],
        components: {
            // ScreenxTemplate,
            PeopleCalendar, BookingSwitch
        },
    }
</script>
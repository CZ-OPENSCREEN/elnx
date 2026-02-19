<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <event-calendar v-bind="$attrs"></event-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch.vue";
    import EventCalendar from "./EventCalendar.vue";

    export default {
        props: ["calendars"],
        components: {
            EventCalendar, BookingSwitch
        },
    }
</script>
<template>
    <elnx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <people-calendar v-bind="$attrs"></people-calendar>
        </template>
    </elnx-template>
</template>

<script>
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch";
    import ElnxTemplate from "./ElnxTemplate";
    import PeopleCalendar from "@screenx/peopleBooking/PeopleCalendar";

    export default {
        props: ["calendars"],
        components: {ElnxTemplate, PeopleCalendar, BookingSwitch},
    }
</script>
<template>
    <screenx-template>
        <template #page>
            <booking-calendar v-bind="$attrs"></booking-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import ScreenxTemplate from "/src/ScreenxTemplate";
    
    import BookingCalendar from "./components/DeviceBookingCalendar";

    export default {
        components: {BookingCalendar, ScreenxTemplate},
        inheritAttrs: false,
    }
</script>

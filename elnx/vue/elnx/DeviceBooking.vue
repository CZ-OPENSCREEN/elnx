<template>
    <screenx-template>
        <template #page>
            <booking-switch :calendars="calendars" class="q-pt-sm"></booking-switch>
            <booking-calendar v-bind="$attrs">
                <template #bookingForm="props">
                    <booking-form v-bind="props" :time-toggle="false">
                        <template #bookingObject="{fields}">
                            <model-autocomplete v-bind="fields.resource"></model-autocomplete>
                        </template>
                    </booking-form>
                </template>
            </booking-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar.vue";
    import BookingForm from "@screenx/sxbooking/BookingForm.vue";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";
    import BookingSwitch from "@screenx/sxbooking/BookingSwitch.vue";

    // import BookingTemplate from "./BookingTemplate";

    export default {
        components: {BookingCalendar, BookingForm, /*BookingTemplate,*/ ModelAutocomplete, BookingSwitch},
        props: ["calendars"],
    }
</script>

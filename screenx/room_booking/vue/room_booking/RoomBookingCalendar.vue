<template>
    <booking-calendar>
        <template #bookingForm="props">
            <booking-form v-bind="props" :time-toggle="null">
                <template #bookingObject="{fields}">
                    <model-autocomplete :prefilter="prefilter" v-bind="fields.resource"></model-autocomplete>
                </template>
            </booking-form>
        </template>
    </booking-calendar>
</template>

<script>
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar";
    import BookingForm from "@screenx/sxbooking/BookingForm";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";

    export default {
        components: {BookingCalendar, BookingForm, ModelAutocomplete},
        setup(){
            return {
                prefilter: {bookable: true}
            }
        }
    }
</script>
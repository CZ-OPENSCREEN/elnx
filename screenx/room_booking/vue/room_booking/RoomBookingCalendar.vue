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
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar.vue";
    import BookingForm from "@screenx/sxbooking/BookingForm.vue";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";

    export default {
        components: {BookingCalendar, BookingForm, ModelAutocomplete},
        setup(){
            return {
                prefilter: {bookable: true}
            }
        }
    }
</script>
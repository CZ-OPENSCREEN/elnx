<template>
    <booking-calendar :booking-types="bookingTypes" :export-exclude="['resource']" :mine-filter="mineFilter">
        <template #bookingForm="props">
            <booking-form no-repeat v-bind="props" :time-toggle="null">
                <template #afterTime="{fields, readonly}">
                    <div v-if="readonly" class="q-mt-sm">
                        <div><strong>{{fields.description.label}}:</strong></div>
                        <div v-html="fields.description.modelValue"></div>
                    </div>
                    <tiny-mce v-else
                        :name="fields.description.name" :model-value="fields.description.modelValue"
                        @update:model-value="fields.description['onUpdate:modelValue']($event)"
                    />

                    <model-autocomplete
                        v-bind="fields.users"
                    />
                </template>
            </booking-form>
        </template>

        <template #day="{event, bookingTypes}">
            {{bookingTypes[event.type].name}} {{event.label}}
            <template v-if="!event.whole_day">{{formatTime(event.date)}}</template>
        </template>
        
    </booking-calendar>
</template>

<script>
    import BookingCalendar from "@screenx/sxbooking/BookingCalendar";
    import BookingForm from "@screenx/sxbooking/BookingForm";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import TinyMce from "./TinyMce";

    export default {
        props: ["bookingTypes"],
        components: {BookingCalendar, BookingForm, TinyMce, ModelAutocomplete},
        setup(){
            function formatTime(d){
                const date = new Date(d);
                return date.toLocaleTimeString().split(":").slice(0, 2).join(":");
            }

            const mineFilter = {
                init: true,
                filter(booking, user){
                    return (new Set([booking.user, ...booking.users])).has(user.pk);
                }
            };

            return {
                formatTime, mineFilter
            }
        }
    }
</script>
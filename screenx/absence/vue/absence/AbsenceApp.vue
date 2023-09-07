<template>
    <screenx-template>
        <template #page>
            <absence-calendar v-bind="$attrs"></absence-calendar>
        </template>
    </screenx-template>
</template>

<script>
    import ScreenxTemplate from "/src/ScreenxTemplate";
    import AbsenceCalendar from "./AbsenceCalendar";

    export default {
        components: {ScreenxTemplate, AbsenceCalendar},
    }
</script>
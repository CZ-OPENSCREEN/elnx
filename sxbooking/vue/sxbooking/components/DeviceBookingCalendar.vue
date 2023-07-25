<template>
    <booking-calendar>
        <template #bookingForm="attrs">
            <booking-form v-bind="attrs"></booking-form>
        </template>

        <template #resource="{event, repetitionLabel, durationLabel, resource, resourceMap}">
            <template v-if="event.type == 'groupSpan'">
                ({{resourceMap[resourceMap[resource].parent].label}})
            </template>
            <template v-else>
                <q-avatar v-if="event.room_restriction" icon="fa fa-exclamation-triangle" class="text-warning" />
                <span>
                    {{chipLabel(event)}}
                </span>
                <q-tooltip>
                    <div>{{event.userLabel || event.username}} {{event.label || ''}}</div>
                    <div v-if="event.project">{{event.project}}: {{event.project_name}}</div>
                    <div v-if="event.experiment">{{event.experiment}}: {{event.experiment_name}}</div>
                    <div v-if="event.room_restriction">
                        <q-icon name="fa fa-exclamation-triangle" class="text-warning"></q-icon>
                        {{event.restriction_label}}
                    </div>
                    <div>{{durationLabel(event)}}</div>
                    <div v-if="event.period">{{repetitionLabel(event)}}</div>
                </q-tooltip>
            </template>
        </template>

        <template #resourceNarrow="{event, repetitionLabel, durationLabel}">
            <q-avatar v-if="event.room_restriction" icon="fa fa-exclamation-triangle" class="text-warning">
                <q-tooltip>{{event.restriction_label}}</q-tooltip>
            </q-avatar>
            <span class="ellipsis">
                {{event.userLabel || event.username}} {{event.label || ''}}
                <template v-if="event.project">
                    {{event.project}}: {{event.project_name}}
                </template>
                {{durationLabel(event)}}
                <template v-if="event.period">
                    {{repetitionLabel(event)}}
                </template>
            </span>
        </template>
    </booking-calendar>
</template>

<script>
    import BookingForm from "./DeviceBookingForm";
    import BookingCalendar from "./BookingCalendar";

    export default {
        components: {
            BookingForm, BookingCalendar
        },
        setup(){
            return {
                chipLabel({username, project_name, label}){
                    return `${username}: ${label || project_name || '-'}`;
                }
            }
        },
    }
    
</script>
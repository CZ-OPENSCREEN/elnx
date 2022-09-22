<template>
    <div>
        <div class="flex justify-center">
            <div class="flex items-center">
                <q-btn icon="fa fa-angle-left" flat @click="addMonth(-1)"></q-btn>
                <div style="min-width: 120px" class="flex justify-center">
                    {{monthLabel}}
                </div>
                <q-btn icon="fa fa-angle-right" flat @click="addMonth(1)"></q-btn>
            </div>
        </div>
        <q-table :rows="rows" :columns="columns" v-bind="$attrs" :pagination="{rowsPerPage: 0}" :rows-per-page-options="[0]">
            <template #body-cell-device="props">
                <q-td :props="props">
                    <a :href="`${bookingUrl}?day=${formatDate(props.row.booked_from)}`">{{props.value}}</a>
                </q-td>
            </template>

            <template #body-cell-type="props">
                <q-td :props="props">
                    {{props.value}}
                    <span v-if="props.row.rejected">
                        <q-icon name="fa fa-times" color="negative" />
                        <q-tooltip>Rejected</q-tooltip>
                    </span>
                </q-td>
            </template>
        </q-table>
    </div>
</template>

<script>
    import axios from "axios";
    import {ref, computed} from "vue";
    import {date} from "quasar";

    import {urls, roundNumber} from "@screenx/core/utils";

    import {repPeriodLabel} from "./composables_calendar";

    export default {
        setup(){
            const rows = ref([]);
            const now = new Date();
            const month = ref(new Date(now.getFullYear(), now.getMonth(), 1));
            let bookingsUrl;
            async function getBookings(){
                const bookings = (await axios.get(
                    bookingsUrl.replace("0000", date.formatDate(month.value, "YYYY-MM-DD")),
                    {
                        params: {
                            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                        }
                    }
                )).data.bookings;
                rows.value = bookings;
            }

            urls("booking:user-bookings", ["0000"]).then(u=>{
                bookingsUrl = u;
                getBookings();
            });

            const bookingUrl = ref("");
            urls("booking:calendar").then(u=>{
                bookingUrl.value = u;
            });

            const monthLabel = computed(function(){
                return date.formatDate(month.value, "MMMM YYYY");
            });

            function addMonth(num){
                month.value = date.addToDate(month.value, {month: num});
                getBookings();
            }

            const columns = [
                {
                    name: "device",
                    label: "Device",
                    field: "device",
                    format(d, row){
                        return d ? d._label : row.group._label;
                    }
                },
                {
                    name: "type",
                    label: "Type",
                    field: "type",
                },
                {
                    name: "booked_from",
                    label: "Booked from",
                    field: "booked_from",
                    format(d){
                        return date.formatDate(new Date(d), "YYYY-MM-DD HH:mm");
                    }
                },
                {
                    name: "duration",
                    label: "Duration [hours]",
                    field: "booked_to",
                    format(d, row){
                        const diff = (new Date(d) - new Date(row.booked_from)) / (60 * 60 * 1000);

                        return roundNumber(diff, 1);
                    }
                },
                {
                    name: "repetitions",
                    label: "Repeat",
                    field: "repetitions",
                    format(val, row){
                        if(row.period){
                            if(val > 1){
                                return `${val}x ${repPeriodLabel(row.period, new Date(row.booked_from))}`
                            }
                            return "Infinite";
                        }
                        return "-";
                    }
                },
            ]

            function formatDate(d){
                return date.formatDate(new Date(d), "YYYY-MM-DD");
            }

            return {
                rows, columns, bookingUrl, formatDate, monthLabel, addMonth
            }
        }
    }
</script>
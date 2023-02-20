<template>
    <q-table :rows="rows" :columns="columns">
        <template #body-cell-device="props">
            <q-td :props="props">
                <a :href="`${bookingUrl}?day=${formatDate(props.row.booked_from)}`">{{props.value}}</a>
            </q-td>
        </template>
    </q-table>
</template>

<script>
    import axios from "axios";
    import {ref} from "vue";
    import {date} from "quasar";

    import {urls} from "/src/screenx/utils";

    export default {
        setup(){
            const rows = ref([]);
            urls("booking:user-bookings", [window.USER.pk]).then(async u=>{
                const bookings = (await axios.get(u)).data.bookings;
                rows.value = bookings;
            });

            const bookingUrl = ref("");
            urls("booking:calendar").then(u=>{
                bookingUrl.value = u;
            });

            const columns = [
                {
                    name: "device",
                    label: "Device",
                    field: "device",
                    format(d){
                        return d._label;
                    }
                },
                {
                    name: "booked_from",
                    label: "Booked from",
                    field: "booked_from",
                    format(d){
                        return new Date(d).toLocaleString();
                    }
                },
                {
                    name: "booked_to",
                    label: "Booked to",
                    field: "booked_to",
                    format(d){
                        return new Date(d).toLocaleString();
                    }
                },
                {
                    name: "repetitions",
                    label: "Repeat",
                    field: "repetitions",
                    format(val, row){
                        if(val > 1){
                            return `${val}x ${row.period}`
                        }
                        return "-";
                    }
                },
            ]

            function formatDate(d){
                return date.formatDate(new Date(d), "YYYY-MM-DD");
            }

            return {
                rows, columns, bookingUrl, formatDate
            }
        }
    }
</script>
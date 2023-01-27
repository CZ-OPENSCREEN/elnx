<template>
    <q-td :props="props">
        {{props.value?._label}} {{dateV}}
    </q-td>
</template>

<script>
    import {ref, computed, toRefs} from "vue";
    import {date} from "quasar";
    export default {
        props: ["props"],
        setup(props) {
            const {props:ps} = toRefs(props);
            const dateV = computed(() => {
                const status = ps.value.row.status.name ? ps.value.row.status.name.toLowerCase() : null;
                if (status) {
                    let d = null;
                    for (const e of ps.value.row.events) {
                        if (e.type === `experiment_${status}`) {
                            return date.formatDate(e.start, 'DD-MM-YYYY');
                        } else if (d < new Date(e.start)) {
                            d = e.start;
                        }
                        // else {
                        //     console.log(d, e.start, d < e.start);
                        // }
                    }
                    if (d) {
                        return date.formatDate(d, 'DD-MM-YYYY');
                    } else {
                        return null;
                    }
                } else {
                    return null;
                }
            });
            return {
                dateV
            }
        }
    }
</script>
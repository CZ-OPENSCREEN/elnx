<template>
    <q-td :props="props" class="cursor-pointer" @click="$emit('addFilter', 'status', {value: [props.value.pk]})">
        <div>{{props.value?._label}}</div>
        <!--div v-if="dateV">{{dateV}}</div-->
    </q-td>
</template>

<script>
    import {computed, toRefs} from "vue";
    import {date} from "quasar";
    export default {
        props: ["props"],
        emits: ["addFilter"],
        setup(props) {
            const {props:ps} = toRefs(props);
            const dateV = computed(() => {
                const status = ps.value.row.status.name ? ps.value.row.status.name.toLowerCase() : null;
                if (status) {
                    let d = null;
                    for (const e of ps.value.row.events) {
                        if (e.type === `experiment_${status}`) {
                            return date.formatDate(e.start, 'DD-MM-YYYY');
                        } else if (d < new Date(e.start)) { // TODO it is not obvious which date should be shown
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
<template>
    <q-td :props="props">
        <template v-if="filter">
            <span class="cursor-pointer" @click="$emit('addFilter', props.col.field, {value: [props.value.pk]})">{{label}}</span>
            <q-btn type="a" :href="href" dense flat size="xs" icon="fa fa-external-link" class="q-ml-xs"></q-btn>
        </template>
        
        <a :href="href" v-bind="$attrs" v-else>
            {{label}}
        </a>
        <div v-if="props.row.status">
            <q-chip dense clickable size="sm" class="text-italic fw-500 q-ma-none q-px-sm" text-color="sx-white" 
                :color="status2color[props.row.status._label]"
                @click.prevent="$emit('addFilter', 'status', {value: [props.row.status.id]})">
                {{ props.row.status._label }}
            </q-chip>
        </div>
    </q-td>
</template>

<script>
    import {computed, toRefs} from "vue";

    export default {
        props: ["props"],
        emits: ["addFilter"],
        setup(props){
            const status2color = {
                "In Progress": "sx-dark-green",
                "Pending": "warning",
                "In Development": "sx-blue",
                "New": "sx-light-black",
                "Terminated": "sx-red",
                "Finished": "sx-black",
                "Accepted": "sx-light-black"
            };
            const {props: pps} = toRefs(props);
            const filter = computed(function(){
                return pps.value.value.constructor === Object;
            });
            
            const label = computed(function(){
                if(filter.value){
                    return pps.value.value._label;
                }
                else{
                    return pps.value.value;
                }
            });


            const href = computed(function(){
                return pps.value.value.detail_url || pps.value.row.detail_url
            });

            return {label, href, filter, status2color};
        }
    }
</script>
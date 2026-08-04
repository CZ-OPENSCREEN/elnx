<template>
    <q-td :props="props">
        <template v-if="filter">
            <span class="cursor-pointer" @click="$emit('addFilter', props.col.field, {value: [props.value.pk]})">{{label}}</span>
            <q-btn type="a" :href="href" dense flat size="xs" icon="fa fa-external-link" class="q-ml-xs"></q-btn>
        </template>

        <a :href="href" v-bind="$attrs" v-else>
            {{label}}
        </a>
    </q-td>
</template>

<script>
    import {computed, toRefs} from "vue";

    export default {
        props: ["props", "url"],
        emits: ["addFilter"],
        setup(props){
            const {props: pps, url} = toRefs(props);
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
                return url.value.replace("0000", pps.value.value?.pk ?? pps.value.row.pk)
            });

            return {label, href, filter};
        }
    }
</script>

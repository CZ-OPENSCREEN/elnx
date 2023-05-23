<template>
    <div>
        <q-toggle toggle-indeterminate v-if="filter.explicit" v-model="pvalue"></q-toggle>
        <q-toggle v-else v-model="pvalue"></q-toggle>
    </div>
</template>

<script>
    import {ref, toRefs, watch, computed} from "vue";

    export default {
        props: ["filter"],
        emits: ["eval"],
        setup(props, {emit}){
            const {filter} = toRefs(props);
            const value = ref(null);
            const pvalue = computed({
                get(){
                    let res = value.value;
                    if(res == null || res == undefined){
                        res = null;
                    }
                    else if(res.constructor === String){
                        res = res.toLowerCase() == 'true' ? true : false;
                    }
                    return res;
                },
                set(val){
                    value.value = val;
                }
            });
            value.value = filter.value.value ? filter.value.value.value : null;
            watch(pvalue, function(val){
                emit("eval",
                    val === null ? null : {
                        value: val,
                    }
                )
            });

            return {pvalue}

        },
    }
</script>
<template>
    <div>
        <q-toggle toggle-indeterminate v-if="filter.explicit" v-model="value"></q-toggle>
        <q-toggle v-else v-model="value"></q-toggle>
    </div>
</template>

<script>
    export default {
        props: ["filter"],
        emits: ["eval"],
        data(){
            const f = this.filter;
            let value = this.filter.explicit ? null : true;
            if(f && f.value && f.value.value !== undefined){
                value = f.value.value;
            } 
            return {
                value,
            }
        },
        watch: {
            value(){
                this.$emit("eval",
                    this.value === null ? null : {
                        value: this.value,
                    }
                )
            },
        },
        mounted(){
            if(this.value !== null){
                this.$emit("eval",
                    {
                        value: this.value,
                    }
                )  
            }
        }
    }
</script>
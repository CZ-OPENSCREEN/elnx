<template>
    // <onto-form :ontoform="form" v-if="form"></onto-form>    
</template>


<script>
    import axios from "axios";
    // import OntoForm from "./OntoForm.vue";

    export default {
        components: {
            // OntoForm
        },
        data(){
            return {
                form: null,
            }
        },
        async mounted(){
            this.form = (await axios.get("/ontotest")).data.form;
        }
    }


    
</script>
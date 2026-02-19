<template>
    <q-list v-bind="events">
        <q-item :key="idx" v-for="(a, idx) in notebookActions" v-bind="a.itemCfg || {}">
            <q-item-section avatar>
                <q-icon :name="a.icon"></q-icon>
            </q-item-section>
            <q-item-section>{{a.label}}</q-item-section>
        </q-item>
    </q-list>
    <q-dialog v-model="dialog">
        <q-card>
            <q-card-section>
                <record-templates></record-templates>
            </q-card-section>
        </q-card>
    </q-dialog>
    <!-- <q-card v-bind="events">
        <q-card-section>
        </q-card-section>
    </q-card> -->
</template> 

<script>
    import {toRefs, computed, ref} from "vue";
    import RecordTemplates from "../components/RecordTemplates.vue";

    export default {
        props: ["cfg", "batchEdit", "config", "actions", "events", "objectsPage"],
        components: {RecordTemplates},
        inheritAttrs: false, 
        // setup(props){
        //     const {actions} = toRefs(props);
        //     const dialog = ref(false);
        //     const notebookActions = computed(function(){
        //         const res = [];
        //         for(const ac of actions.value){
        //             if(ac.itemCfg.href == "templates"){
        //                 ac.itemCfg.type = "div";
        //                 ac.itemCfg.onClick = function(evt){
        //                     evt.stopPropagation();
        //                     evt.preventDefault();
        //                     dialog.value = true;
        //                 }
        //                 delete ac.itemCfg.href;
        //             }
        //             res.push(ac);
        //         }
        //         return res;
        //     });
        //     return {
        //         notebookActions, dialog
        //     }
        // }
    }
</script>
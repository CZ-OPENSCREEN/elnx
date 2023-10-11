<template>
    <q-dialog ref="dialogRef" @hide="onDialogHide" :persistent="persistent">
        <q-card>
            <dialog-header :closeButton="!persistent" v-if="!noHeader">{{title}}</dialog-header>
            <q-card-section v-for="c in contentArray">
                <template v-if="c.message">
                    <div v-if="c.html" v-html="c.message">
                    </div>
                    <div v-else="c.html">
                        {{c.message}}
                    </div>
                </template>
                <q-input v-if="c.type == 'input'" v-bind="c.props"></q-input>
                <q-option-group v-else-if="c.type == 'optiongroup'" :type="c.groupType" v-bind="c.props.value"
                />

                    
            </q-card-section>
            <q-card-actions align="right">
                <q-btn color="primary" label="Cancel" v-if="cancel" @click="onDialogCancel" />
                 <q-btn color="primary" label="OK" @click="onOk" :disable="!isValid" />
            </q-card-actions>
        </q-card>
        
    </q-dialog>
</template>

<script>
import {computed, toRefs, ref} from "vue";
import {useDialogPluginComponent} from 'quasar'
import DialogHeader from "./DialogHeader";

export default {
    components: {DialogHeader},
    props: {
        title: String,
        content: {
            type: [Array, Object],
            default(){
                return [];
            }
        },
        cancel: {
            type: Boolean,
            default: false,
        },
        noHeader: {
            type: Boolean,
            default: false,
        },
        persistent: {
            type: Boolean,
            default: false,
        }
    },
    emits: [
        ...useDialogPluginComponent.emits
    ],
    setup(props){
        const {content} = toRefs(props);
        const {dialogRef, onDialogHide, onDialogOK, onDialogCancel} = useDialogPluginComponent();

        const models = [];
        const validations = ref([]);
        let singleForm = false;
        const contentArray = computed(function(){
            const res = [];
            let iter = content.value;
            if(iter.constructor !== Array){
                iter = [iter];
                singleForm = true;
            }
            for(const c of iter){
                const item = {
                    html: Boolean(c.html),
                };
                let model;
                if(c.message){
                    item.message = c.message;
                    // res.push({message: c.message});
                    // models.push(null);
                }
                if(c.type == 'input'){
                    model = ref(c.model || '');
                    // models.push(model);
                    item.type = "input",
                    item.props = {
                        ...c.props || {},
                        modelValue: model,
                        "onUpdate:modelValue": function(v){
                            model.value = v;
                        }
                    }
                }
                else if(c.type == "options"){
                    const type = c.optionsType || 'radio';
                    model = ref(c.model || "");
                    // models.push(model);
                    if(type == "checkbox" || type == "toggle"){
                        if(c.model === null || c.model === undefined){
                            model.value = [];
                        }
                    }
                    item.type = "optiongroup";
                    item.groupType = type;
                    item.props = ref({
                        ...c.props || {},
                        modelValue: model,
                        "onUpdate:modelValue": function(v){
                            model.value = v;
                        },
                    });
                }
                if(c.isValid){
                    validations.value.push(function(){
                        return c.isValid(model.value);
                    });
                }
                else{
                    validations.value.push(function(){
                        return true;
                    })
                }
                if(model){
                    models.push(model);
                }
                res.push(item);
            }
            return res;
        });

        const isValid = computed(function(){
            let res = true;
            for(const v of validations.value){
                if(!v()){
                    return false;
                }
            }
            return true;
        });

        function onOk(){
            let res = models.map(x=>x.value);
            if(singleForm && res.length){
                res = res[0];
            }
            onDialogOK(res);
        }

        return {
            dialogRef, onDialogHide, onDialogOK, onDialogCancel, contentArray, isValid, onOk,
        }
    }
}
</script>
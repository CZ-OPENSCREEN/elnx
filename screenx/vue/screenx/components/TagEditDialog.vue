<template>
    <q-dialog :model-value="modelValue" persistent>
        <q-card>
            <dialog-header>
                <slot name="dialogHeader">
                    Edit tags
                </slot>
            </dialog-header>
            <q-card-section>
                <tag-widget v-bind="$attrs" v-model="tags" :model="model" :pk="pk"></tag-widget>
            </q-card-section>
            <q-card-actions>
                <q-btn color="primary" label="Cancel" v-close-popup></q-btn>
                <q-btn color="primary" label="Save" v-close-popup @click="editTags"></q-btn>
            </q-card-actions>
        </q-card>
    </q-dialog>
</template>


<script>
import axios from "axios";
import {ref, watch, toRefs}  from "vue";
import {Cookies} from "quasar";

import DialogHeader from "@screenx/core/components/DialogHeader.vue";
import {urls} from "@screenx/core/utils.js";

import TagWidget from "./forms/TagWidget.vue";

export default {
    components: {TagWidget, DialogHeader},
    props: ["model", "pk", "modelValue"],
    emits: ["update:tags"],
    setup(props, {emit}){
        const {modelValue, pk, model} = toRefs(props);
        const tags = ref([]);
        watch(modelValue, async (val)=>{
            if(val){
                const t = (await axios.get(await urls("tags"), {
                    params: {
                        pk: pk.value,
                        model: model.value,
                    }
                })).data.tags;
                tags.value = t.map(x=>{
                    return {name: x};
                })
            }
        });

        async function editTags(){
            await axios.put(await urls("tags"), {
                pk: pk.value,
                model: model.value,
                tags: tags.value.map(t=>t.name),
            }, {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            });
            emit("update:tags", tags.value.map(t=>t.name));
        }

        return {tags, editTags};
    },
}
    
</script>
<template>
    <q-btn icon="fa fa-tag" @click="dialog=true" v-bind="$attrs">
        <q-tooltip>Edit tags</q-tooltip>
    </q-btn>
    <tag-edit-dialog v-model="dialog" :model="model" :pk="pk" @update:tags="$emit('update:tags', $event)" />

    <!-- <q-btn icon="fa fa-tag" @click="openDialog()" v-bind="$attrs">
        <q-tooltip>Edit tags</q-tooltip>
    </q-btn>
    <q-dialog v-model="dialog">
        <q-card>
            <dialog-header>Edit tags</dialog-header>
            <q-card-section>
                <tag-widget v-model="tagsBuffer" :model="model" :pk="pk"></tag-widget>
            </q-card-section>
            <q-card-actions>
                <q-btn color="primary" label="Cancel" v-close-popup></q-btn>
                <q-btn color="primary" label="Save" v-close-popup @click="$emit('update:tags', tagsBuffer.map(t=>t.name))"></q-btn>
            </q-card-actions>
        </q-card>
    </q-dialog> -->

</template>


<script>
import TagWidget from "./forms/TagWidget";
import TagEditDialog from "./TagEditDialog";
import DialogHeader from "@screenx/core/components/DialogHeader";
import {urls} from "@screenx/core/utils";

export default {
    components: {TagWidget, DialogHeader, TagEditDialog},
    props: ["model", "pk"],
    emits: ["update:tags"],
    data(){
        return {
            dialog: false,
        }
    },
}
    
</script>
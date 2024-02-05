<template>
    <q-card>
        <dialog-header>
            Custom sort records
            <template #right>
                <q-btn flat icon="fa fa-undo" @click="historyBack" :disable="sortHistoryIdx >= sortHistory.length - 1"></q-btn>
                <q-btn flat icon="fa fa-redo" @click="historyForth" :disable="sortHistoryIdx == 0"></q-btn>
            </template>
        </dialog-header>
        <q-card-section>
            <div class="flex justify-between">
                <div>
                    <q-btn color="primary" icon="fa fa-check-square" flat @click="checkToggle"></q-btn>
                    <span>
                        <q-btn color="primary" icon="fa fa-times-square" flat @click="removeFromSort" :disable="recSortCheck.length == 0"></q-btn>
                        <q-tooltip>Remove selected record from custom sorting</q-tooltip>
                    </span>
                    <span class="q-ml-md">
                        <q-btn @click="sortBy('created')" :color="sortColor('created')" :icon-right="sortIcon('created')">Created</q-btn>
                        <q-btn @click="sortBy('modified')" :color="sortColor('modified')" :icon-right="sortIcon('modified')" class="q-ml-sm">Modified</q-btn>
                    </span>
                </div>
                <div class="flex">
                    <div class="q-gutter-sm">
                        <q-btn icon="fa fa-times" label="Cancel" color="secondary" v-close-popup />
                        <q-btn @click="del" icon="fa fa-trash" label="Remove" color="negative">
                            <q-tooltip>Remove custom sorting</q-tooltip>
                        </q-btn>
                        <q-btn @click="confirm" icon="fa fa-check" label="Confirm" color="accent" />
                    </div>
                </div>
            </div>
            <div class="flex q-mt-md">
                <v-draggable @sort="dragSort" v-model="recSort" item-key="id" :component-data="{dense: true, bordered: true, separator: true}" tag="QList">
                    <template #item="{element, index}">
                        <q-item class="bg-grey-3 q-pa-sm" style="cursor: grab;">
                            <q-item-section avatar>
                                <q-checkbox v-model="recSortCheck" :val="element.id"></q-checkbox>
                            </q-item-section>
                            <q-item-section class="fw-600">
                                <q-item-label overline>
                                    <q-icon name="fa fa-calendar-alt"></q-icon>
                                    {{new Date(element.created).toLocaleString()}}
                                </q-item-label>
                                <q-item-label>{{element.label}}</q-item-label>
                            </q-item-section>
                        </q-item>
                    </template>
                </v-draggable>
            </div>
        </q-card-section>
    </q-card>
</template>

<script>
    import {toRefs} from "vue";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import VDraggable from 'vuedraggable'

    import recSort from "../composables/recSort";

    export default {
        components: {VDraggable, DialogHeader},
        props: ["project", "collection"],
        emits: ["sort"],
        setup(props, {emit, ...rest}){
            const {project, collection} = toRefs(props);
            return recSort(project, collection, emit); 
        }
    }
</script>
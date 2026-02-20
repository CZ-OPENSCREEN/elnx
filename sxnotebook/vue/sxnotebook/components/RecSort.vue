<template>
    <q-card>
        <dialog-header>
            Custom record sort
            <template #right>
                <q-btn flat icon="fa fa-undo" @click="historyBack" :disable="sortHistoryIdx >= sortHistory.length - 1"></q-btn>
                <q-btn flat icon="fa fa-redo" @click="historyForth" :disable="sortHistoryIdx == 0"></q-btn>
            </template>
        </dialog-header>
        
        <q-card-section>
            <div class="flex justify-between">
                <div class="flex grid-gap-025">
                    <q-btn @click="sortBy('created')" class="fs-08 q-px-md" dense :color="sortColor('created')" :icon-right="sortIcon('created')">Created</q-btn>
                    <q-btn @click="sortBy('modified')" class="fs-08 q-px-md" dense :color="sortColor('modified')" :icon-right="sortIcon('modified')">Modified</q-btn>
                </div>

                <div class="flex grid-gap-05">

                    <q-btn color="primary" size="sm" icon="fa fa-ban" @click="removeFromSort" :disable="recSortCheck.length == 0">
                        <q-tooltip>Omit selected records from custom sorting</q-tooltip>
                    </q-btn>
                    <q-btn color="primary" size="sm" icon="fa fa-check" @click="checkToggle">
                        <q-tooltip>Select/Unselect all</q-tooltip>
                    </q-btn>
                </div>
            </div>

            <div class="flex q-mt-sm q-pt-sm" style="border-top: dashed #d2d2d2 1px;">
                <v-draggable @sort="dragSort" v-model="recSort" item-key="id" :component-data="{dense: true, bordered: false, separator: false}" tag="QList" 
                    class="grid-gap-025 d-grid">
                    
                    <template #item="{element, index}">
                        <q-item class="bg-sx-light-gray" style="cursor: grab; padding: 0.25rem 0.5rem">
                            
                            <div class="flex items-center no-wrap grid-gap-025 q-pr-md">
                                <q-btn :disable="index == 0" dense color="primary" size="sm" icon="far fa-arrow-to-top" @click="move(element, 'top')">
                                    <q-tooltip>Move to top</q-tooltip>
                                </q-btn>

                                <q-btn :disable="index == 0" dense color="primary" size="sm" icon="far fa-arrow-up" @click="move(element, 'up')">
                                    <q-tooltip>Move up</q-tooltip>
                                </q-btn>
                                <q-btn :disable="index == recSort.length - 1" dense color="primary" size="sm" icon="far fa-arrow-down" @click="move(element, 'down')">
                                    <q-tooltip>Move down</q-tooltip>
                                </q-btn>
                                <q-btn :disable="index == recSort.length - 1" dense color="primary" size="sm" icon="far fa-arrow-to-bottom" @click="move(element, 'bottom')">
                                    <q-tooltip>Move to bottom</q-tooltip>
                                </q-btn>
                            </div>
                            
                            <q-item-section class="fw-600 q-py-xs full-width">
                                <q-item-label>{{element.label}}</q-item-label>
                                <div class="flex grid-gap-1 fs-06 q-mt-xs text-sx-light-black">
                                    <div class="flex items-center grid-gap-025">
                                        <q-icon name="fa fa-calendar-alt"></q-icon>
                                        {{new Date(element.record_created).toLocaleString()}}
                                    </div>
                                    
                                    <div class="flex items-center grid-gap-025">
                                        <q-icon name="fa fa-edit"></q-icon>
                                        {{new Date(element.created).toLocaleString()}}
                                    </div>
                                </div>
                            </q-item-section>
                            
                            
                                <q-checkbox v-model="recSortCheck" :val="element.id"></q-checkbox>
                            
                        </q-item>
                    </template>

                </v-draggable>
            </div>

            <div class="flex grid-gap-025 justify-between q-mt-sm q-pt-sm" style="border-top: dashed #d2d2d2 1px">
                <q-btn @click="del" icon="far fa-undo" class="fs-08" label="Default" color="sx-blue">
                    <q-tooltip>Restore default sorting</q-tooltip>
                </q-btn>
                
                <div class="flex grid-gap-025">
                    <q-btn icon="fa fa-times" class="fs-08" label="Cancel" color="sx-dark-gray" v-close-popup />
                    <q-btn @click="confirm" icon="fa fa-check" class="fs-08" label="Confirm" color="sx-dark-green" />
                </div>
            </div>
        </q-card-section>
    </q-card>
</template>

<script>
    import {toRefs} from "vue";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import VDraggable from 'vuedraggable'

    import recSort from "../composables/recSort.js";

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
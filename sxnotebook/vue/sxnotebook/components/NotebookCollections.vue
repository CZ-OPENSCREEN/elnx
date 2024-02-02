<template>
    <div>
        <div class="bg-sx-black text-sx-white fs-07 q-pa-md">
            <a @click.prevent="$emit('selectNode', -1)" :href="projectUrl" class="text-sx-white q-my-sm fs-08 fw-500">Project: {{project.name}}</a>
            <!-- <div class="q-mt-sm ellipsis-2-lines" style="max-width: 300px">{{ lproject.description }}</div> -->
            
            <div class="flex items-center grid-gap-025 q-mt-sm q-pt-sm" style="border-top: solid white 1px">
                <!-- <i class="fas fa-info-circle fs-15 q-mr-xs text-sx-black"></i> -->
                <q-chip size="sm" color="sx-dark-green" class="text-sx-white fs-06 q-ma-none">
                    <q-tooltip>Created</q-tooltip>
                    <i class="far fa-file-plus q-mr-xs"></i>
                    {{ new Date(project.created).toLocaleString() }}
                </q-chip>
                
                <q-chip v-if="project.edited" size="sm" color="sx-dark-gray" class="text-sx-white fs-06 q-ma-none">
                    <q-tooltip>Last edited</q-tooltip>
                    <i class="far fa-edit q-mr-xs"></i>
                    {{ new Date(project.edited).toLocaleString() }}
                </q-chip>
                
                <q-chip v-if="project.signed" size="sm" color="sx-blue" class="text-sx-white fs-06 q-ma-none">
                    <q-tooltip>Signed</q-tooltip>
                    <i class="far fa-file-signature q-mr-xs"></i>
                    {{ new Date(project.signed).toLocaleString() }}
                </q-chip>
            </div>
        </div>

        <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm">
            <div class="flex justify-between q-px-xs q-py-sm text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                    <i class="far fa-users"></i>
                    People
                </div>
            </div>

            <div class="q-pa-xs flex grid-gap-025">
                <q-chip class="text-sx-white q-ma-none fs-07 lh-1" size="sm" color="sx-light-black" v-for="r in project.roles">
                    <i :class="role2icon[r.role]" class="q-mr-xs"></i>
                    {{ r.user.fullname }}
                </q-chip>
            </div>
        </div>

        <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm" v-if="nodes && nodes.length">
            <div class="flex justify-between q-pa-xs text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                    <i class="far fa-copy"></i>
                    Collections
                    <div class="sx-count fs-08 bg-sx-white text-sx-black">{{ collectionCount }}</div>
                </div>
                
                <div class="flex items-center grid-gap-025">
                    <q-btn @click="filterCollections=!filterCollections" :color="filterCollections ? 'sx-blue' : 'secondary'" size="sm" icon="far fa-filter" class="q-px-sm">
                        <q-tooltip>
                            Filter collections
                        </q-tooltip>
                    </q-btn>                
                    
                    <q-btn @click="addCollection" color="sx-dark-green" size="sm" icon="fas fa-plus" class="q-px-sm" v-if="contributor">
                        <q-tooltip>
                            Add collection
                        </q-tooltip>
                    </q-btn>
                </div>
            </div>
            
            <q-input v-if="filterCollections" placeholder="Filter collections" v-model="collFilter" clearable rounded outlined dense class="q-px-sm q-pt-xs fs-07">
                <template #append>
                    <i class="far fa-filter fs-1"></i>
                </template>
            </q-input>

            <!-- <div
                @click.prevent="$emit('selectNode', -1)"
                class="cursor-pointer flex grid-gap-05 items-center fs-08 fw-600 w-100 bg-sx-black text-sx-white q-ma-xs q-py-sm q-px-sm"
                style="border-radius: 3px;"
                :class="{'drop-target': dropzone === null}"
                @dragenter="dragEnter($event, null)" @drop="drop($event, null)" @dragover="dragOver"
            >
                <div class="flex justify-between full-width no-wrap relative-position">
                    <div class="flex grid-gap-05 items-center full-width">
                        <i class="far fa-clipboard-list fs-12 text-sx-green"></i>
                        <div class="ellipsis" style="max-width: 75%">{{ project.name }}</div>
                    </div>
                    <collection-count v-if="projectSummary" :node="projectSummary" :supervisor="supervisor"></collection-count>
                </div>
            </div> -->

            <root-collection
                :node="rootCollection" :supervisor="supervisor" :project="project"
                @click.prevent="$emit('selectNode', -1)" :class="{'drop-target': dropzone === null}"
                @dragenter="dragEnter($event, null)" @drop="drop($event, null)" @dragover="dragOver"
            >
                <q-menu touch-position context-menu v-if="contributor && nodes.length > 1">
                    <q-list>
                        <q-item
                            clickable @click="collSort=rootCollection;collSortItems=[...nodes];" v-close-popup
                        >
                            <q-item-section avatar>
                                <q-icon name="fa fa-sort-alt"></q-icon>
                            </q-item-section>
                            <q-item-section>Sort collections</q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>
            </root-collection>

            <q-tree
                id="collections-tree" v-if="nodes"
                :nodes="nodes" node-key="id" label-key="name" v-model:expanded="nodesExpanded"
                @lazy-load="getChildren" :selected="collection?.id || null"
                icon="fas fa-chevron-circle-right" class="q-pl-md fs-08 q-pr-xs q-pb-xs" selected-color="white"
                :default-expand-all="$q.screen.gt.sm" @update:selected="$.emit('selectNode', $event)" :filter="collFilter"
            >
                <template #default-header="{node}">
                    <div
                        :draggable="contributor" @dragstart="dragStart($event, node)" @dragenter="dragEnter($event, node)"
                        @drop="drop($event, node)" @dragover="dragOver"
                        class="flex justify-between items-center full-width q-pl-xs no-wrap grid-gap-05 tree-node"
                        :class="{'drop-target': dropzone?.id === node.id}" @dragleave="dragLeave"
                    >   
                        <q-menu touch-position context-menu v-if="contributor">
                            <q-list>
                                <q-item clickable @click="rename(node)" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-edit"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Rename</q-item-section>
                                </q-item>
                                <q-item clickable @click="del(node)" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-trash"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Delete</q-item-section>
                                </q-item>
                                <q-item clickable @click="editColTags=node" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-tag"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Edit tags</q-item-section>
                                </q-item>
                                <q-item clickable @click="collSort=node;collSortItems=[...node.children];" v-close-popup :disable="!node.children || node.children.length < 2">
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-sort-alt"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Sort sub-collections</q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                        <div>
                            <div class="fw-600">
                                {{node.name}}
                                <i v-if="node.summary" class="fs-06 fw-400 q-ml-xs edited">
                                    <q-tooltip>Last edit: {{new Date(node.summary.edited).toLocaleString()}}</q-tooltip>
                                    <i class="far fa-edit"></i>
                                    {{ new Date(node.summary.edited).toDateString() }}
                                </i>
                            </div>
                        </div>
                        <collection-count :node="node" :supervisor="supervisor"></collection-count>
                        <!-- <div class="sx-count flex no-wrap items-center">
                            <q-badge color="blue" rounded floating class="fw-600" v-if="supervisor && node.summary?.to_sign > 0">
                                {{node.summary.to_sign < 9 ? node.summary.to_sign : '9+'}}
                            </q-badge>
                            <q-badge color="negative" rounded floating v-else-if="node.has_concept[0]" />
                            <q-badge color="warning" rounded floating v-else-if="node.has_concept[1]" />
                            <q-tooltip>
                                Number of records
                                <template v-if="node.summary && node.summary.deleted > 0"> ({{node.summary.deleted}} hidden)</template>
                                <template v-if="supervisor && node.summary?.to_sign">, {{node.summary.to_sign}} record to be signed</template>
                                <template v-if="node.has_concept[0]"> (has concept)</template>
                                <template v-if="node.has_concept[1]"> (has revision concept)</template>
                            </q-tooltip>
                            <i class="fas fa-list-alt q-mr-xs" style="line-height: inherit;"></i>
                            {{ node.summary ? node.summary.record_count : 0}}
                        </div>-->
                    </div>
                </template>
            </q-tree>
        </div>
        
        <template v-else-if="nodes && nodes.length == 0">
            <root-collection
                :node="rootCollection" :supervisor="supervisor" :project="project"
                
            />
            <template v-if="contributor">
                <q-btn
                    label="Add collection" color="sx-dark-green" class="q-mt-sm full-width fw-600 fs-08" size="sm" square icon="fas fa-plus-circle"
                    @click="addCollection"
                ></q-btn>
                
                <div class="sx-hint flex items-center q-mt-sm q-pa-md q-pl-md fs-1">
                    <div class="fw-500">
                        <i class="fas fa-info-circle q-mr-xs"></i>
                        There are no collections here
                    </div>
                    <div class="fs-07 q-mt-sm">Collections are set of notebook records enabling you to group records that belong together (<a href="https://elnx-docs.chembio.cz/collections/" target="_blank" class="fw-600">Docs <i class="far fa-external-link"></i></a>)</div>
                </div>
            </template>
        </template>

        <tag-edit-dialog
            model="sxnotebook.collection" :pk="editColTags?.id" :model-value="editColTags!==null"
            @hide="editColTags=null" @update:tags="editColTags.tags=$event"
            :autocomplete-filter="{project: project.id}"
        >
            <template #dialogHeader>
                Edit tags for collection {{editColTags.name}}
            </template>
        </tag-edit-dialog>
        
        <q-dialog v-model="addNewCol" persistent>
            <q-card style="width: 400px;">
                <q-card-section class="q-dialog__title">
                    Add new collection to {{collection ? collection.name : project.name}}
                </q-card-section>
                <q-card-section>
                    <q-input v-model="newColName" label="Collection name"></q-input>
                    <tag-widget model="sxnotebook.collection" v-model="newColTags"></tag-widget>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn color="primary" label="Cancel" v-close-popup></q-btn>
                    <q-btn color="primary" label="Confirm" @click="newColConfirm" :disable="newColName.length < 2"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <q-dialog :model-value="collSortItems!==null" persistent @hide="collSort=null;collSortItems=null;" id="coll-sort-dialog" position="left">
            <q-card>
                <dialog-header>Sort collections</dialog-header>
                <q-card-section style="min-width: 400px;">
                    <v-draggable v-model="collSortItems" item-key="id" :component-data="{dense: true}" tag="QList">
                        <template #item="{element, index}">
                            <q-item style="cursor: grab;">
                                <q-item-section>
                                    <div class="flex justify-between items-center full-width q-pl-xs no-wrap grid-gap-05 node">
                                        <div class="flex">
                                            <q-btn :disable="index == 0" dense flat icon="fa fa-arrow-alt-to-top" @click="move(element, 'top')" />
                                            <q-btn :disable="index == 0" dense flat icon="fa fa-arrow-alt-up" @click="move(element, 'up')" />
                                            <q-btn :disable="index == collSortItems.length - 1" dense flat icon="fa fa-arrow-alt-down" @click="move(element, 'down')" />
                                            <q-btn :disable="index == collSortItems.length - 1" dense flat icon="fa fa-arrow-alt-to-bottom" @click="move(element, 'bottom')" />
                                        </div>
                                        <div>
                                            <div class="fw-600">
                                                {{element.name}}
                                                <i v-if="element.summary" class="fs-06 fw-400 q-ml-xs edited">
                                                    <q-tooltip>Last edit: {{new Date(element.summary.edited).toLocaleString()}}</q-tooltip>
                                                    <i class="far fa-edit"></i>
                                                    {{ new Date(element.summary.edited).toDateString() }}
                                                </i>
                                            </div>
                                        </div>
                                        <collection-count :node="element"></collection-count>
                                    </div>
                                </q-item-section>
                            </q-item>
                        </template>
                    </v-draggable>
                    <!-- <q-list>
                    </q-list> -->
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn v-close-popup label="Cancel" color="secondary"></q-btn>
                    <q-btn label="Confirm" color="accent" @click="confirmSort"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<style scoped>
    .drop-target{
        outline: dotted var(--q-accent) 3px;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {Dialog} from "quasar";
    import axios from "axios";
    import collectionTree from "../composables/collections";
    import TagEditDialog from "@screenx/core/components/TagEditDialog";
    import TagWidget from "@screenx/core/components/forms/TagWidget";
    import CollectionCount from "./CollectionCount";
    import RootCollection from "./RootCollection";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import VDraggable from 'vuedraggable'

    export default {
        props: ["projectUrl", "project", "collectionId", "supervisor", "contributor"],
        emits: ["selectNode", "dropCollection", "update:collection", "update:projectSummary", "update:rootCollection"],
        components: {TagEditDialog, TagWidget, CollectionCount, RootCollection, DialogHeader, VDraggable},
        setup(props, {emit}){
            const {project, collectionId} = toRefs(props);
            const {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, updateCollectionTree, getCollectionParents,
                addCollectionTree, fetchCollectionTree, /*addCollection,*/ moveColection, renameColection, deleteCollection, initCollections,
                addNewCol, newColName, newColTags, newColConfirm, addCollection, projectSummary, rootCollection, collectionCount, sortColections
            } = collectionTree(project, collectionId, emit);
            
            const role2icon = {
                "supervisor": "far fa-user-crown",
                "external": "far fa-id-card-alt",
                "screener": "far fa-user-cog",
                "researcher": "far fa-user-cog",
                "reader": "far fa-book-reader",
            };

            const collFilter = ref("");
            const dropzone = ref(false);
            const dragItem = ref(null);
            // let dropped = false;
            let dragCounter = 0;
            let filterCollections = ref(false);

            function droppable(node){
                if(dragItem.value){
                    if(dragItem.value.id !== node?.id && dragItem.value.parent_id != (node?.id || null)){
                        if(node){
                            for(const p of getCollectionParents(node)){
                                if(p.id == dragItem.value.id){
                                    return false;
                                }
                            }
                        }
                        return true;
                    }
                    return false
                }
                return true;
            }

            function dragStart(evt, node){
                dragItem.value = node;
                evt.dataTransfer.effectAllowed = "move";
                dragCounter = 0;
            }

            function dragEnd(evt, node){
                dragItem.value = null;
                dropzone.value = false;
                // if(!dropped){
                // }
            }

            function dragEnter(evt, node){
                evt.preventDefault();
                dropzone.value = droppable(node) ? node : false;
                dragCounter++;

            }

            function drop(evt, node){
                evt.preventDefault();
                if(droppable(node)){
                    // dropped = true;
                    if(dragItem.value){
                        Dialog.create({
                            message: `Do you rally want to move collection <b>${dragItem.value.name}</b> to <b>${(node || project.value).name}</b>`,
                            html: true,
                            cancel: true,
                        }).onOk(function(){
                            moveColection(dragItem.value, node);
                        }).onDismiss(function(){
                            dropzone.value = false;
                            dragItem.value = null;
                        });
                    }
                    else{
                        emit("dropCollection", evt.dataTransfer.getData("text/plain"), node);
                        dropzone.value = false;
                        dragItem.value = null;
                    }
                }
                else{
                    dropzone.value = false;
                    dragItem.value = null;
                }
            }

            function dragOver(evt){
                evt.preventDefault();
            }

            function dragLeave(evt){
                dragCounter--;
                if(dragCounter == 0){
                    dropzone.value = false;
                    // dragItem.value = null;
                }
            }

            function rename(coll){
                Dialog.create({
                    message: `Rename collection <b>${coll.name}</b>`,
                    html: true,
                    prompt: {
                        model: coll.name,
                        type: "text"
                    },
                    cancel: true,
                }).onOk(val=>{
                    renameColection(coll, val);
                });
            }

            function del(coll){
                Dialog.create({
                    message: `Are you sure you want to <b>DELETE</b> collection <b>${coll.name}</b> and all its sub-collections`,
                    html: true,
                    cancel: true,
                }).onOk(val=>{
                    deleteCollection(coll, val);
                });
            }

            const editColTags = ref(null);

            // function updateProjectSummary(summary){
            //     projectSummary.value = summary;
            //     emit("update:projectSummary", summary);
            // }

            const collSort = ref(null);
            const collSortItems = ref(null);

            function move(element, where){
                const i = collSortItems.value.indexOf(element);
                const e = collSortItems.value.splice(i, 1)[0];
                switch(where){
                    case "top":
                        collSortItems.value.unshift(e);
                        break;
                    case "up":
                        collSortItems.value.splice(i - 1, 0, e);
                        break;
                    case "down":
                        collSortItems.value.splice(i + 1, 0, e);
                        break;
                    case "bottom":
                        collSortItems.value.push(e);
                        break;
                }
            }

            async function confirmSort(){
                await sortColections(collSort.value, collSortItems.value.map(x=>x.id));
                collSort.value = null;
                collSortItems.value = null;
            }

            return {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap,
                updateCollectionTree, getCollectionParents, addCollectionTree, fetchCollectionTree,
                /*addCollection,*/ collFilter, initCollections, dragStart, dragEnter, dragEnd, drop,
                dragOver, dropzone, rename, del, dragLeave, filterCollections, role2icon, editColTags,
                addNewCol, newColName, newColTags, newColConfirm, addCollection, projectSummary, rootCollection,
                /*updateProjectSummary, */collectionCount, collSort, collSortItems, move, confirmSort
            }
        }
    }
</script>
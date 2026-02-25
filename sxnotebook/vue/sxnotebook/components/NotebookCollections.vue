<template>
    <div>
        <div class="bg-sx-black text-sx-white fs-07 q-pa-md">
            <a :href="projectDetailUrl" class="text-sx-white q-my-sm fs-08 fw-500">Project: {{project.name}}</a>
            
            <div class="flex items-center grid-gap-025 q-mt-sm q-pt-sm" style="border-top: solid white 1px">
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
                <q-chip clickable :color="personFilter?.id === r.user.id ? 'sx-dark-green' : 'sx-light-black'" class="text-sx-white q-ma-none fs-07 lh-1" size="sm" v-for="r in project.roles" @click="$emit('filterByPerson', r.user)">
                    <i :class="role2icon[r.role]" class="q-mr-xs"></i>
                    {{ r.user.fullname }}
                </q-chip>
            </div>
        </div>

        <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm" v-if="project.project_parent_id">
            <div class="flex justify-between q-px-xs q-py-sm text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                    <img class="icon" :src="project_icon" alt="" />
                    Parent project
                </div>
            </div>

            <div class="q-pa-xs flex grid-gap-025">
                <a :href="projectNotebookUrl(project.project_parent.pk)"  class="text-sx-white q-ma-none fs-07 lh-1">
                <q-chip class="text-sx-white q-ma-none fs-07 lh-1" size="sm" color="sx-light-black">
                    {{ project.project_parent.pk }}: {{ project.project_parent._label }}
                </q-chip>
                </a>
            </div>
        </div>

        <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm" v-if="project.children?.length > 0">
            <div class="flex justify-between q-px-xs q-py-sm text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                    <img class="icon" :src="project_icon" alt="" />
                    Subprojects
                </div>
            </div>

            <div class="q-pa-xs flex grid-gap-025">
                <a :href="projectNotebookUrl(s.pk)"  class="text-sx-white q-ma-none fs-07 lh-1" v-for="s in project.children">
                <q-chip class="text-sx-white q-ma-none fs-07 lh-1" size="sm" color="sx-light-black">
                    {{ s.pk }}: {{ s._label }}
                </q-chip>
                </a>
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
                    
                    <q-btn @click="addCollection()" color="sx-dark-green" size="sm" icon="fas fa-plus" class="q-px-sm" v-if="contributor">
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

            <root-collection
                :node="rootCollection" :supervisor="supervisor" :project="project"
                @click.prevent="$emit('selectNode', -1)" :class="{'drop-target': dropzone.id === rootCollection.id}"
                @dragenter="dragEnter($event, rootCollection)" @drop="drop($event, rootCollection)" @dragover="dragOver"
            >
                <q-menu touch-position context-menu v-if="contributor">
                    <q-list>
                        <q-item
                            clickable @click="collSort=rootCollection;collSortItems=[...nodes];" v-close-popup
                            v-if="nodes.length > 1"
                        >
                            <q-item-section avatar>
                                <q-icon name="fa fa-sort-alt"></q-icon>
                            </q-item-section>
                            <q-item-section>Sort collections</q-item-section>
                        </q-item>
                        <q-item clickable @click="sortCol=rootCollection" v-close-popup>
                            <q-item-section avatar>
                                <q-icon name="fa fa-sort-shapes-up"></q-icon>
                            </q-item-section>
                            <q-item-section>Custom record sort</q-item-section>
                        </q-item>
                        <q-item clickable @click="importDialog=true; importCollection=null;" v-close-popup>
                            <q-item-section avatar>
                                <q-icon name="fa fa-download" class="fa-rotate-180"></q-icon>
                            </q-item-section>
                            <q-item-section>Import records</q-item-section>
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
                        :class="{'drop-target': dropzone?.id === node.id, 'highlighted-collection': highlightedCollections && highlightedCollections[node.id]}" @dragleave="dragLeave" @dragend="dragEnd"
                    >   
                        <q-menu touch-position context-menu v-if="contributor">
                            <q-list>
                                <q-item clickable @click="addCollection(node)" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-plus"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Add sub-collection</q-item-section>
                                </q-item>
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
                                <q-item clickable @click="sortCol=node" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-sort-shapes-up"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Custom record sort</q-item-section>
                                </q-item>
                                <q-item clickable @click="importDialog=true; importCollection=node;" v-close-popup>
                                    <q-item-section avatar>
                                        <q-icon name="fa fa-download" class="fa-rotate-180"></q-icon>
                                    </q-item-section>
                                    <q-item-section>Import records</q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                        <div>
                            <div class="fw-600 relative-position">
                                {{node.name}}
                                <i v-if="node.summary" class="fs-06 fw-400 q-ml-xs edited">
                                    <q-tooltip>Last edit: {{new Date(node.summary.edited).toLocaleString()}}</q-tooltip>
                                    <i class="far fa-edit"></i>
                                    {{ new Date(node.summary.edited).toDateString() }}
                                </i>
                                <q-badge v-if="highlightedCollections && highlightedCollections[node.id]"
                                    class="absolute-top-left flex flex-center hit-count-badge"
                                    floating rounded dense >
                                    {{highlightedCollections[node.id] < 9 ? highlightedCollections[node.id] : '9+'}}
                                    <q-tooltip>
                                        Number of filtered records
                                    </q-tooltip>
                                </q-badge>
                            </div>
                        </div>
                        <collection-count :node="node" :supervisor="supervisor"></collection-count>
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
                    @click="addCollection()"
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
                    Add new collection to {{addCollectionTo?.name || project.name}}
                </q-card-section>
                <q-card-section>
                    <q-input autofocus v-model="newColName" label="Collection name" @keydown.enter="newColConfirm"></q-input>
                    <tag-widget model="sxnotebook.collection" v-model="newColTags"></tag-widget>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn color="primary" label="Cancel" v-close-popup></q-btn>
                    <q-btn color="primary" label="Confirm" @click="newColConfirm" :disable="newColName.length < 2"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <q-dialog :model-value="collSortItems!==null" persistent @hide="collSort=null;collSortItems=null;" id="coll-sort-dialog" position="left"
            style="width: clamp(350px, 400px, 100dvw)">
            <q-card>
                <dialog-header>Sort collections</dialog-header>
                <q-card-section style="padding: 0.25rem">
                    <v-draggable v-model="collSortItems" item-key="id" :component-data="{dense: true}" tag="QList">
                        <template #item="{element, index}">
                            <q-item style="cursor: grab; padding: 0.1rem">
                                <q-item-section>
                                    <div class="flex justify-between items-center full-width no-wrap grid-gap-05 node">
                                        <div class="flex no-wrap grid-gap-025">
                                            <span>
                                                <q-btn :disable="index == 0" dense color="primary" icon="far fa-arrow-to-top" @click="move(element, 'top')" />
                                                <q-tooltip>Move to top</q-tooltip>
                                            </span>

                                            <span>
                                                <q-btn :disable="index == 0" dense color="primary" icon="far fa-arrow-up" @click="move(element, 'up')" />
                                                <q-tooltip>Move up</q-tooltip>
                                            </span>
                                            <span>
                                                <q-btn :disable="index == collSortItems.length - 1" dense color="primary" icon="far fa-arrow-down" @click="move(element, 'down')" />
                                                <q-tooltip>Move down</q-tooltip>
                                                
                                            </span>
                                            <span>
                                                <q-btn :disable="index == collSortItems.length - 1" dense color="primary" icon="far fa-arrow-to-bottom" @click="move(element, 'bottom')" />
                                                <q-tooltip>Move to bottom</q-tooltip>
                                            </span>
                                        </div>
                                        <div class="fw-500 text-left full-width fs-08 q-px-md">
                                            {{element.name}}
                                            <!-- <i v-if="element.summary" class="fs-06 fw-400 q-ml-xs edited">
                                                <q-tooltip>Last edit: {{new Date(element.summary.edited).toLocaleString()}}</q-tooltip>
                                                <i class="far fa-edit"></i>
                                                {{ new Date(element.summary.edited).toDateString() }}
                                            </i> -->
                                        </div>
                                        <!-- <collection-count class="fs-07" :node="element"></collection-count> -->
                                    </div>
                                </q-item-section>
                            </q-item>
                        </template>
                    </v-draggable>
                    <!-- <q-list>
                    </q-list> -->
                </q-card-section>
                <q-card-actions align="right" style="border-top: dashed #d2d2d2 1px" class="q-mx-sm">
                    <q-btn v-close-popup label="Cancel" color="sx-dark-gray" icon="far fa-times" class="fs-08"></q-btn>
                    <q-btn label="Confirm" icon="far fa-check" color="sx-dark-green" @click="confirmSort" class="fs-08"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <q-dialog :model-value="sortCol!==null" @hide="sortCol=null">
            <rec-sort @sort="handleSort" :project="project" :collection="sortCol"></rec-sort>
        </q-dialog>

        <import-notebooks
            :project="project" :collection="importCollection" v-model="importDialog"
            @submitted="importDialog=false"
        />
    </div>
</template>

<style scoped>
    .drop-target{
        outline: dotted var(--q-accent) 3px;
    }

    .highlighted-collection{
        background-color: rgba(109, 169, 0, 0.25);
    }

    .hit-count-badge{
        background-color: var(--sx-dark-green);
        width: 18px;
        opacity: 0.6;
        top: -10px;
        left: -12px;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {Dialog, Cookies} from "quasar";
    import axios from "axios";
    import VDraggable from 'vuedraggable'
    import TagEditDialog from "@screenx/core/components/TagEditDialog.vue";
    import TagWidget from "@screenx/core/components/forms/TagWidget.vue";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import {urls, safeHtml} from "@screenx/core/utils.js";
    import CollectionCount from "./CollectionCount.vue";
    import RootCollection from "./RootCollection.vue";
    import collectionTree from "../composables/collections.js";
    import RecSort from "./RecSort.vue";
    import ImportNotebooks from "./ImportNotebooks.vue";

    export default {
        props: ["projectUrl", "project", "collectionId", "supervisor", "contributor", "personFilter", "highlightedCollections"],
        emits: ["selectNode", "dropCollection", "update:collection", "update:projectSummary", "update:rootCollection", "sort", "filterByPerson"],
        components: {
            TagEditDialog, TagWidget, CollectionCount, RootCollection,
            DialogHeader, VDraggable, RecSort, ImportNotebooks,
        },
        setup(props, {emit}){
            const {project, collectionId} = toRefs(props);
            const {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, updateCollectionTree, getCollectionParents,
                addCollectionTree, fetchCollectionTree, /*addCollection,*/ moveColection, renameColection, deleteCollection, initCollections,
                addNewCol, newColName, newColTags, newColConfirm, addCollection, projectSummary, rootCollection, collectionCount, sortColections,
                recSort, initCustomRecSort, recSortCheck, checkToggle, removeFromSort, sortBy, sortedBy, sortColor, sortIcon, sortOrder,
                sortHistory, sortHistoryIdx, historyBack, historyForth, dragSort, addCollectionTo
            } = collectionTree(project, collectionId, emit);
            
            const role2icon = {
                "supervisor": "far fa-user-crown",
                "external": "far fa-id-card-alt",
                "screener": "far fa-user-cog",
                "researcher": "far fa-user-cog",
                "reader": "far fa-book-reader",
            };

            const project_icon = require("@screenx/core/assets/img/icons/project_icon.svg")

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
                        const item = dragItem.value;
                        Dialog.create({
                            message: safeHtml`Do you rally want to move collection <b>${item.name}</b> to <b>${(node || project.value).name}</b>`,
                            html: true,
                            cancel: true,
                        }).onOk(function(){
                            moveColection(item, node);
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
                // console.log("dropped");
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
                    message: safeHtml`Rename collection <b>${coll.name}</b>`,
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
                    message: safeHtml`Are you sure you want to <b>DELETE</b> collection <b>${coll.name}</b> and all its sub-collections`,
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

            const sortCol = ref(null);

            function handleSort(){
                sortCol.value = null;
                emit("sort");
            }

            const projectDetailUrl = ref("");
            const projectNotebookUrlBase = ref("");
            urls([
                ["notebooks:detail", [project.value.pk]],
                ["notebook:project", ["0000"]]]
            ).then((u)=>{
                projectDetailUrl.value = u[0];
                projectNotebookUrlBase.value = u[1];
            }
            );
            function projectNotebookUrl(pk){
                return projectNotebookUrlBase.value.replace("0000", pk);
            }

            const importDialog = ref(false);
            const importCollection = ref(null);

            return {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap,
                updateCollectionTree, getCollectionParents, addCollectionTree, fetchCollectionTree,
                /*addCollection,*/ collFilter, initCollections, dragStart, dragEnter, dragEnd, drop,
                dragOver, dropzone, rename, del, dragLeave, filterCollections, role2icon, editColTags,
                addNewCol, newColName, newColTags, newColConfirm, addCollection, projectSummary, rootCollection,
                /*updateProjectSummary, */collectionCount, collSort, collSortItems, move, confirmSort, sortCol, handleSort,
                projectDetailUrl, projectNotebookUrl, addCollectionTo, importDialog, importCollection, /*recordImportForm, submitImport, importFile, */
                project_icon
            }
        }
    }
</script>

<template>
    <div>
        <div class="bg-sx-light-gray q-py-sm" style="border-bottom: solid var(--sx-light-black) 2px;">
            <div class="d-grid grid-md-col-4 q-px-lg justify-between items-center grid-gap-05">
                <div class="flex items-center fw-500 fs-08 grid-gap-05 q-pt-sm grid-md-col-span-3">
                    <div class="flex items-center grid-gap-01">
                        <i class="fas fa-book q-mr-sm"></i>
                        <a :href="notebookUrl">ELN</a>
                    </div>
                    <span class="text-sx-dark-gray fw-600">/</span>
                    <div>
                        <a @click.prevent="collection=null" :href="projectUrl">{{ lproject.name }}</a>
                    </div>

                    <template v-if="collection">
                        <template v-for="parent in getCollectionParents()">
                            <span class="text-sx-dark-gray fw-600">/</span>
                            <div>
                                <a @click.prevent="collection=parent.id" :href="parent.url">{{ parent.name }}</a>
                            </div>    
                        </template>
                        <span class="text-sx-dark-gray fw-600">/</span>
                        <div>
                            {{ collection.name }}
                        </div>
                    </template>
                </div>
                <notebook-search
                    :project="lproject" :collection="collection"
                    @search-select="search"
                ></notebook-search>
            </div>
        </div>
        
        <div class="q-pa-md d-grid grid-md-col-5 grid-gap-1" style="row-gap: 1rem">
            <div>
                <div class="bg-sx-black text-sx-white fs-07 q-pa-md">
                    <a @click.prevent="collection=null" :href="projectUrl" class="text-sx-white q-my-sm fs-07 fw-500 text-italic">Project: {{lproject.name}}</a>
                    <!-- <div class="q-mt-sm ellipsis-2-lines" style="max-width: 300px">{{ lproject.description }}</div> -->
                    
                    <div class="flex items-center grid-gap-025 q-mt-sm q-pt-sm" style="border-top: solid white 1px">
                        <!-- <i class="fas fa-info-circle fs-15 q-mr-xs text-sx-black"></i> -->
                        <q-chip size="sm" color="sx-dark-green" class="text-sx-white fs-06 q-ma-none">
                            <q-tooltip>Created</q-tooltip>
                            <i class="far fa-file-plus q-mr-xs"></i>
                            {{ new Date(lproject.created).toLocaleString() }}
                        </q-chip>
                        
                        <q-chip v-if="lproject.edited" size="sm" color="sx-dark-gray" class="text-sx-white fs-06 q-ma-none">
                            <q-tooltip>Last edited</q-tooltip>
                            <i class="far fa-edit q-mr-xs"></i>
                            {{ new Date(lproject.edited).toLocaleString() }}
                        </q-chip>
                        
                        <q-chip v-if="lproject.signed" size="sm" color="sx-blue" class="text-sx-white fs-06 q-ma-none">
                            <q-tooltip>Signed</q-tooltip>
                            <i class="far fa-file-signature q-mr-xs"></i>
                            {{ new Date(lproject.signed).toLocaleString() }}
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
                        <q-chip class="text-sx-white q-ma-none fs-07" size="sm" color="sx-light-black" v-for="r in lproject.roles">
                            <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                            {{ r.user.fullname }}
                        </q-chip>
                    </div>
                </div>

                <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm">
                    <div class="flex justify-between q-pa-xs text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                        <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                            <i class="far fa-copy"></i>
                            Collections
                            <div class="sx-count fs-08 bg-sx-white text-sx-black">{{ collectionCount }}</div>
                        </div>
                        
                        <q-btn @click="addCollection" color="sx-dark-green" circle size="sm" icon="fas fa-plus" class="q-px-sm">
                            <q-tooltip>
                                Add collection
                            </q-tooltip>
                        </q-btn>                
                    </div>
                    <q-input placeholder="Filter collections" v-model="collFilter" clearable rounded outlined dense class="q-px-sm">
                        <template #append>
                            <q-icon name="fa fa-filter"></q-icon>
                        </template>
                    </q-input>
                    <q-tree
                        id="collections-tree" v-if="nodes"
                        :nodes="nodes" node-key="id" label-key="name" v-model:expanded="nodesExpanded"
                        @lazy-load="getChildren" v-model:selected="selectedNode"
                        icon="fas fa-chevron-circle-right" class="fs-08 q-pa-xs" selected-color="white"
                        default-expand-all @update:selected="nodeSelected" :filter="collFilter"
                    >
                        <template #default-header="{node}">
                            <div class="flex justify-between items-center full-width q-pl-xs no-wrap grid-gap-05">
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
                                <div class="sx-count flex no-wrap items-center">
                                    <q-badge color="negative" rounded floating v-if="node.has_concept[0]"></q-badge>
                                    <q-badge color="warning" rounded floating v-else-if="node.has_concept[1]"></q-badge>
                                    <q-tooltip>
                                        Number of records
                                        <template v-if="node.has_concept[0]"> (has concept)</template>
                                        <template v-if="node.has_concept[1]"> (has revision concept)</template>
                                    </q-tooltip>
                                    <i class="fas fa-list-alt q-mr-xs" style="line-height: inherit;"></i>
                                    {{ node.summary ? node.summary.record_count : 0}}
                                </div>
                            </div>
                        </template>
                    </q-tree>
                </div>
            </div>

            <div class="grid-md-col-span-4">

                <div class="full-width flex items-center justify-between q-pa-sm q-pl-md bg-sx-black text-sx-white grid-gap-05" 
                    style="position: sticky; top: 3rem; z-index: 10; border-top: solid white 1px;">
                    <div class="flex q-py-sm">
                        <template v-if="collection">
                            <i class="far fa-copy q-mr-sm"></i>
                            <h4 class="q-my-none fs-1 fw-500">
                                {{ collection.name }}
                            </h4>
                        </template>
                        
                        <h4 v-else class="q-my-none fs-1 fw-500">
                            Project: {{lproject.name}}
                        </h4>
                    </div>

                    <q-pagination
                        v-if="pages && pages > 1"
                        v-model="page" :max="pages" :max-pages="6" boundary-numbers color="grey-2" active-color="accent"
                    />

                    <div class="flex items-center grid-gap-025">
                        <q-btn color="sx-dark-gray" class="q-px-sm fs-08 fw-600" size="sm">
                            <i class="far fa-list-alt fs-12"></i>
                            <span class="q-pl-sm fs-12">{{ recIds.length }}</span>
                            <q-tooltip>Number of records</q-tooltip>
                        </q-btn>
                        <q-btn @click="recSign(true)" v-if="supervisor && records.length" color="sx-blue" class="q-pl-sm fs-08 fw-600" size="sm">
                            <i class="far fa-file-signature fs-12"></i>
                            <span class="q-pl-sm fs-08">Sign all</span>
                            <q-tooltip>Sign all unsigned records record</q-tooltip>
                        </q-btn>
                        <q-btn-dropdown
                            @click="checkConcept()" split :disable-dropdown="newRecConcept"
                            color="sx-dark-green" size="sm" class="fw-600"
                        >  
                            <q-list>
                                <q-item clickable class="relative-position">
                                    <q-item-section>
                                        Import .mht file
                                    </q-item-section>
                                    <input
                                        type="file" @change="importChanged" ref="importRef" accept=".mht,.mhtml"
                                        class="absolute full-width full-height" style="left: 0px; top: 0px; opacity: 0;"
                                    >
                                </q-item>
                            </q-list>
                            <template #label>
                                <q-badge color="red" rounded floating v-if="newRecConcept"></q-badge>
                                <i class="fas fa-plus-square fs-15"></i>
                                <span class="q-pl-sm fs-08">Record</span>
                                <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
                            </template>
                        </q-btn-dropdown>
                    </div>
                    
                </div>

                <q-dialog persistent :model-value="addRecord!==false" full-width @hide="recFormHide" :seamless="editorFullscreen">

                    <q-card class="bg-sx-light-gray" style="max-width: 1024px !important">
                        <record-form
                            @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                            @added="recAdded" @revised="recRevised" @editor-fullscreen="editorFullscreen=$event"
                            class="q-pa-md" :concept="concept" @concept="handleConcept" :defaults="recDefaults"
                            :form="form" :project="lproject" :collection="collection"

                        ></record-form>
                    </q-card>
                </q-dialog>
            
                <q-timeline id="timeline" color="sx-dark-green" class="q-mt-md q-pl-md full-width" ref="timeline">

                    <q-timeline-entry
                        v-for="(rec, idx) in records"
                        :title="rec.latest.label"
                        :subtitle="new Date(rec.latest.created).toLocaleString()"
                        icon="far fa-text" ref="timelineEntryRefs"
                    >

                        <record-component :record="rec" @reviseRecord="checkConcept($event)" ref="recordRefs">
                            <template #buttons-left>
                                <q-btn v-if="rec.latest.signed_time" color="sx-blue" icon="far fa-check-circle" class="q-px-sm">
                                    <q-tooltip>Signed by {{rec.latest.signed_by.fullname}} on {{new Date(rec.latest.signed_time).toLocaleString()}}</q-tooltip>
                                </q-btn>
                                <q-btn icon="fa fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(rec)" class="q-px-sm">
                                    <q-tooltip>Sign record</q-tooltip>
                                </q-btn>
                            </template>
                            
                        </record-component>
                    </q-timeline-entry>
                </q-timeline>
            </div>
        </div>
        
        <q-page-sticky position="bottom-right" :offset="[18, 18]" style="z-index: 20">
            <q-btn @click="checkConcept()" color="sx-dark-green" fab icon="fas fa-plus" size="xl">
                <q-badge color="red" rounded floating v-if="newRecConcept"></q-badge>
                <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
            </q-btn>
        </q-page-sticky>
    </div>
</template>

<style>
    #timeline .q-timeline__content{
        border: solid var(--sx-gray) 1px;
        margin: 1rem 0rem 1rem 0rem;
        padding: 1.5rem;
        -webkit-box-shadow: 0 5px 6px -6px #777;
        -moz-box-shadow: 0 5px 6px -6px #777;
        box-shadow: 0 5px 6px -6px #777;
        /*border-radius: 2px;*/
    }

    #collections-tree .q-tree__node--selected{
        background-color: var(--sx-light-black) !important;
    }

    #collections-tree .q-tree__node--selected .sx-count{
        background-color: var(--sx-dark-green);
    }

    #collections-tree .q-tree__node .q-icon{
        color: var(--sx-dark-green);
    }

    #collections-tree .q-tree__node--selected .q-icon{
        color: white;
    }

    #collections-tree .q-tree__node--selected .edited{
        color: var(--sx-light-gray);
    }

    #collections-tree .q-tree__node-header{
        padding: 0.25rem;
        padding-left: 0.5rem;
        background-color: var(--sx-light-gray);
    }

    #collections-tree .q-tree__node{
        padding-bottom: 0px;
    }
</style>

<style scoped>
    h4{
        line-height: 1;
    }

    .collection + .collection {
        border-top: solid #d2d2d2 1px;
    }

</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch, nextTick} from "vue";
    import {Notify} from "quasar";
    import {pagination} from "@maddogcz/pagination";
    import {urls} from "@screenx/core/utils";
    import RecordForm from "./RecordForm";
    import RecordComponent from "./RecordComponent";
    import NotebookSearch from "./NotebookSearch";
    import collectionTree from "./composablesTree";
    import ntb from "./composablesNotebook";

    export default {
        components: {
            RecordForm, RecordComponent, NotebookSearch
        },
        props: [
            "project", "collectionId", "collectionCount", // "collections",
            "form", "supervisor", "hasConcept"
        ],
        setup(props){
            const {project, collectionId, hasConcept} = toRefs(props);
            // const colId = ref(collectionId.value);
            const lhasConcept = ref(hasConcept.value);
            const lproject = ref(project.value);
            const recDefaults = ref(null);
            const jumpToRec = ref(null);  // after next ID fetch, jump o rec ID

            const projectUrl = ref("");
            const notebookUrl = ref("");
            urls([
                ["notebook:project", [lproject.value.id]],
                ["notebook:notebook"]
            ]).then(([purl, nurl])=>{
                projectUrl.value = purl;
                notebookUrl.value = nurl;
            });

            
            const records = ref([]);
            const recIds = ref([]);
            const {page, pages, onPage, objectsPage} = pagination(recIds);
            onPage.value = 15;

            const addRecord = ref(false);
            const concept = ref(null);
            const postGetRecords = [];

            const {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, updateCollectionTree, getCollectionParents,
                addCollectionTree, fetchCollectionTree // treeRef, 
            } = collectionTree(project, collectionId);

            function recPage(id){
                // on which page the record if `id` is
                const idx = recIds.value.indexOf(id);
                return Math.floor(idx / onPage.value + 1);
            }

            const {
                checkConcept, recSign, addCollection, handleConcept, getRecords, search, importChanged,
                importRef, timelineEntryRefs, recordRefs, getRecIds
            } = ntb(
                lproject, collection, records, concept, lhasConcept, addRecord, collectionMap, recDefaults,
                addCollectionTree, updateCollectionTree, postGetRecords, jumpToRec, recPage, page
            )

            watch(objectsPage, async function(val, oldVal){
                let same = true;
                if(val.length == oldVal.length){
                    for(let i=0; i<val.length; i++){
                        if(val[i] != oldVal[i]){
                            same = false;
                            break;
                        }
                    }
                }
                else{
                    same = false;
                }
                if(!same){
                    records.value = await getRecords(val);
                    await nextTick();
                    while(postGetRecords.length){
                        postGetRecords.shift()();
                    }
                }
            });

            const initWatcher = watch(nodes, async function(val){
                if(val){
                    recIds.value = await getRecIds();
                    initWatcher();
                }
            }, {immediate: true})


            addEventListener("popstate", event=>{
                // console.log(event?.state?.collection || null);
                collection.value = event?.state?.collection || null;
            });

            watch(collection, async function(val, old){
                if(val?.id != old?.id){
                    selectedNode.value = val?.id || null;
                    // records.value = await getRecords(objectsPage.value);
                    page.value = 1;
                    recIds.value = await getRecIds();
                    if(jumpToRec.value){
                        // setPageRec(jumpToRec.value);
                        page.value = recPage(jumpToRec.value);
                        jumpToRec.value = null;
                    }
                    // recIds.value = ids;
                    window.history.pushState(
                        {collection: collection.value?.id || null}, null,
                        collection.value ? collection.value.url : await urls("notebook:project", [lproject.value.id])
                    );
                }
            });

            function nodeSelected(n){
                // disallow just unselection node
                if(n){
                    collection.value = n;
                }
                else{
                    selectedNode.value = collection.value.id
                }
            }

            function postSave(collection=null, edited=null){
                if(collection){
                    updateCollectionTree(collection);
                }
                if(edited){
                    lproject.value.edited = edited;
                }
            }


            function recRevised(rec, ...args){
                for(let i=0; i < records.value.length; i++){
                    const e = records.value[i];
                    if(e.id == rec.id){
                        records.value[i] = rec;
                        break;
                    }
                }
                postSave(...args);

                addRecord.value = false;
                Notify.create({
                    message: "New revision of record added",
                    type: "positive",
                });
            }

            function recAdded(rec, ...args){
                // records.value.unshift(rec);
                recIds.value.unshift(rec.id);
                addRecord.value = false;
                lhasConcept.value = false;

                postSave(...args);
                
                Notify.create({
                    message: "New record added",
                    type: "positive",
                });
            }

            const editorFullscreen = ref(false);
            function recFormHide(){
                addRecord.value = false;
                editorFullscreen.value = false;
                recDefaults.value = null;
                concept.value = null;
            }

            const newRecConcept = computed(function(){
                if(collection.value){
                    return collection.value.has_concept[0];
                }
                else{
                    return lhasConcept.value;
                }
            });

            const collFilter = ref("");

            return {
                records, addRecord, addCollection, recRevised, recAdded, notebookUrl, projectUrl,
                checkConcept, concept, recSign, lhasConcept, handleConcept, getChildren, nodeSelected,
                collection, selectedNode, nodesExpanded, nodes, getCollectionParents, editorFullscreen, recFormHide,
                lproject, newRecConcept, search, timelineEntryRefs, recordRefs, importChanged, importRef, recDefaults,
                page, pages, recIds, collFilter
            }
        },
    }
</script>
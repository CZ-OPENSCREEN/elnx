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
            
            <notebook-collections
                :projectUrl="projectUrl" :project="lproject" :collection-id="collectionId"
                :collectionCount="collectionCount" ref="collections"
            />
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
                        <template v-if="recMove">
                            <q-btn color="sx-dark-gray" class="q-px-sm fs-08 fw-600" size="sm">
                                <i class="far fa-list-alt fs-12"></i>
                                <span class="q-pl-sm fs-12">{{ recSelected.length }}</span>
                                <q-tooltip>Selected records</q-tooltip>
                            </q-btn>
                            <q-btn label="Select all" color="positive" icon="fa fa-check" @click="recSelected=[...recIds]"></q-btn>
                            <q-btn label="Cancel" color="negative" icon="fa fa-times" @click="recMove=false;recSelected=[]"></q-btn>
                        </template>
                        <template v-else>
                            <q-btn color="sx-black" class="q-px-sm fs-08 fw-600" size="sm">
                                <i class="far fa-list-alt fs-12"></i>
                                <span class="q-pl-sm fs-12">{{ recIds.length }}</span>
                                <q-tooltip>Number of records</q-tooltip>
                            </q-btn>
                            <q-btn-dropdown
                                @click="checkConcept()" split :disable-dropdown="newRecConcept"
                                color="sx-dark-green" class="fw-600"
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
                                    <i class="fas fa-plus fs-15"></i>
                                    <!-- <span class="q-pl-sm fs-08">Record</span> -->
                                    <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
                                </template>
                            </q-btn-dropdown>
                            <q-btn icon="fa fa-bars" color="sx-light-black">
                                <q-menu style="min-width: 200px; max-width: 100%">
                                    <q-list>
                                        <q-item clickable @click="recMove=true">
                                            <q-item-section>Move records</q-item-section>
                                        </q-item>
                                        <q-item clickable @click="recSign(true)" v-if="supervisor && records.length" color="sx-blue" class="q-pl-sm fs-08 fw-600" size="sm">
                                            <i class="far fa-file-signature fs-12"></i>
                                            <span class="q-pl-sm fs-08">Sign all</span>
                                            <q-tooltip>Sign all unsigned records record</q-tooltip>
                                        </q-item>
                                    </q-list>
                                </q-menu>
                            </q-btn>
                        </template>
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
            
                <div id="timeline" color="sx-dark-green" class="d-grid grid-gap-1 q-mt-md full-width" ref="timeline" style="max-width: 100%">

                    <div
                        v-for="(rec, idx) in records"
                        ref="timelineEntryRefs"
                        class="relative-position q-pa-lg timeline-record"
                        style="border: solid #e2e2e2 1px; border-top: solid gray 3px; max-width: 100%"

                    >
                        <q-checkbox v-if="recMove" :model-value="recSelected.indexOf(rec.id) > -1" @update:model-value="selectRecord(rec.id)"></q-checkbox>
                        <div class="fs-07 fw-600 text-sx-dark-gray">
                            <i class="far fa-calendar-alt q-mr-xs"></i>
                            {{new Date(rec.latest.created).toLocaleString()}}
                        </div>
                        
                        <div class="fw-500 fs-15 q-mt-md">{{ rec.latest.label }}</div>

                        <!-- <template #subtitle> -->
                        <!-- </template> -->

                        <record-component :record="rec" @reviseRecord="checkConcept($event)" ref="recordRefs">
                            <template #buttons-left>
                                <q-btn dense flat v-if="rec.latest.signed_time" color="sx-blue" icon="far fa-check-circle" class="q-px-sm">
                                    <q-tooltip>Signed by {{rec.latest.signed_by.fullname}} on {{new Date(rec.latest.signed_time).toLocaleString()}}</q-tooltip>
                                </q-btn>
                                <q-btn flat dense icon="far fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(rec)" class="q-px-sm">
                                    <q-tooltip>Sign record</q-tooltip>
                                </q-btn>
                            </template>
                            
                        </record-component>
                    </div>
                </div>

                <!-- <q-timeline id="timeline" color="sx-dark-green" class="q-mt-md q-pl-md full-width" ref="timeline">

                    <q-timeline-entry
                        v-for="(rec, idx) in records"
                        :title="rec.latest.label"
                        icon="far fa-text" ref="timelineEntryRefs"
                    >

                        <template #subtitle>
                            <q-checkbox v-if="recMove" :model-value="recSelected.indexOf(rec.id) > -1" @update:model-value="selectRecord(rec.id)"></q-checkbox>
                            {{new Date(rec.latest.created).toLocaleString()}}
                        </template>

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
                </q-timeline> -->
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
    #timeline .timeline-record{
        /*border: solid var(--sx-gray) 1px;
        margin: 1rem 0rem 1rem 0rem;
        padding: 1.5rem;*/
        -webkit-box-shadow: 0 5px 6px -6px #777;
        -moz-box-shadow: 0 5px 6px -6px #777;
        box-shadow: 0 5px 6px -6px #777;
        /*border-radius: 2px;*/
    }
    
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
    // import collectionTree from "./composablesTree";
    import NotebookCollections from "./NotebookCollections";
    import ntb from "./composablesNotebook";

    export default {
        components: {
            RecordForm, RecordComponent, NotebookSearch, NotebookCollections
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
            const collections = ref(null);
            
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

            function getCollectionParents(){
                if(collections.value){
                    return collections.value.getCollectionParents()
                }
                return [];
            }

            // const {
            //     collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, updateCollectionTree, getCollectionParents,
            //     addCollectionTree, fetchCollectionTree // treeRef, 
            // } = collectionTree(project, collectionId);

            function recPage(id){
                // on which page the record if `id` is
                const idx = recIds.value.indexOf(id);
                return Math.floor(idx / onPage.value + 1);
            }

            const {
                checkConcept, recSign, /*addCollection,*/ handleConcept, getRecords, search, importChanged,
                importRef, timelineEntryRefs, recordRefs, getRecIds, collection
            } = ntb(
                lproject, collections, /*collection,*/ records, concept, lhasConcept, addRecord, /*collectionMap,*/ recDefaults,
                /*addCollectionTree, updateCollectionTree, */ postGetRecords, jumpToRec, recPage, page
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

            const initWatcher = watch(collection, async function(val){
                if(val !== false){
                    recIds.value = await getRecIds();
                    initWatcher();
                    watch(collection, async function(val, old){
                        if(val === false){
                            return;
                        }
                        if(val?.id != old?.id){
                            collections.value.selectedNode = val?.id || null;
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
                }
            }, {immediate: true});
            // watch(collections, function(){


            // });



            addEventListener("popstate", event=>{
                // console.log(event?.state?.collection || null);
                collections.value.collection.value = event?.state?.collection || null;
            });


            // function nodeSelected(n){
            //     // disallow just unselection node
            //     if(n){
            //         collection.value = n;
            //     }
            //     else{
            //         selectedNode.value = collection.value.id
            //     }
            // }

            function postSave(collection=null, edited=null){
                if(collection){
                    collections.value.updateCollectionTree(collection);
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

            const recMove = ref(false);
            const recSelected = ref([]);

            // const selSet = computed(function(){
            //     return new Set([...recSelected.value]);
            // });

            function selectRecord(id){
                // console.log(selSet.value);
                const idx = recSelected.value.indexOf(id);
                if(idx < 0){
                    recSelected.value.push(id)
                }
                else{
                    recSelected.value.splice(idx, 1);
                }
            }

            return {
                records, addRecord, recRevised, recAdded, notebookUrl, projectUrl,
                checkConcept, concept, recSign, lhasConcept, handleConcept,
                collection, getCollectionParents, editorFullscreen, recFormHide,
                lproject, newRecConcept, search, timelineEntryRefs, recordRefs, importChanged, importRef, recDefaults,
                page, pages, recIds, collections, recMove, recSelected, selectRecord
            }
        },
    }
</script>
<template>
    <div>
        <div id="notebook-top" class="bg-sx-black text-sx-white q-py-sm" style="border-top: solid white 1px">
            <div class="d-grid grid-md-col-4 q-px-lg justify-between items-center grid-gap-05">
                <!-- <div class="flex items-center fw-500 fs-07 grid-gap-05 q-pt-sm grid-md-col-span-3">
                    <div class="flex items-center grid-gap-01">
                        <i class="fas fa-book q-mr-sm"></i>
                        <a :href="notebookUrl">ELN</a>
                    </div>
                    <span class="text-sx-gray fw-600">/</span>
                    <div>
                        <a @click.prevent="collection=null" :href="projectUrl">{{ lproject.name }}</a>
                    </div>

                    <template v-if="collection">
                        <template v-for="parent in getCollectionParents()">
                            <span class="text-sx-gray fw-600">/</span>
                            <div>
                                <a @click.prevent="collection=parent.id" :href="parent.url">{{ parent.name }}</a>
                            </div>    
                        </template>
                        <span class="text-sx-gray fw-600">/</span>
                        <div>
                            {{ collection.name }}
                        </div>
                    </template>
                </div> -->
                <!-- <notebook-search
                    :project="lproject" :collection="collection"
                    @search-select="search"
                ></notebook-search> -->
            </div>
        </div>
        
        <div id="notebook-content" class="q-pa-md d-grid grid-md-col-5 grid-gap-1" style="row-gap: 1rem">
            
            <notebook-collections
                :projectUrl="projectUrl" :project="lproject" :collection-id="collectionId"
                :collectionCount="collectionCount" ref="collections" @selectNode="handleSelectNode"
                id="left-wrapper" :supervisor="supervisor" @dropCollection="drop"
            />
            <div class="grid-md-col-span-4">
                
                <div id="notebook-breadcrumbs" class="text-sx-white bg-sx-black text-italic q-pb-xs q-pt-sm q-px-md flex items-center fw-400 fs-07 grid-gap-05">
                    <a :href="notebookUrl"><i class="text-sx-green far fa-book q-mr-sm"></i>ELN</a>
                    <span class="text-sx-gray fw-600">/</span>
                    
                    <div style="max-width: 200px" class="ellipsis">
                        <a @click.prevent="collection=null" :href="projectUrl">{{ lproject.name }}</a>
                    </div>

                    <template v-if="collection">
                        <template v-for="parent in getCollectionParents()">
                            <span class="text-sx-gray fw-600">/</span>
                            <div>
                                <a @click.prevent="collection=parent.id" :href="parent.url">{{ parent.name }}</a>
                            </div>    
                        </template>
                        <span class="text-sx-gray fw-600">/</span>
                        <div>
                            {{ collection.name }}
                        </div>
                    </template>
                </div>

                <div class="full-width q-pa-sm q-pl-md bg-sx-black text-sx-white grid-gap-05" 
                    style="position: sticky; top: 3rem; z-index: 10; border-top: solid white 1px;">
                    <div class="flex items-center justify-between grid-gap-05">
                        <div class="flex items-center grid-gap-025">
                            <template v-if="collection">
                                <i class="far fa-copy q-mr-sm"></i>
                                <h4 class="q-my-none fs-1 fw-500">
                                    {{ collection.name }}
                                    <q-badge class="q-ml-xs fs-12 q-py-xs fw-600">{{ recIds.length }}
                                        <q-tooltip>Number of records</q-tooltip>
                                    </q-badge>
                                </h4>
                            </template>
                            
                            <h4 v-else class="q-my-none fs-1 fw-500">
                                Project: {{lproject.name}}
                                <q-badge class="q-ml-xs fs-12 q-py-xs fw-600">{{ recIds.length }}
                                    <q-tooltip>Number of records</q-tooltip>
                                </q-badge>
                            </h4>
                        </div>
                        
                        <q-pagination
                            v-if="pages && pages > 1"
                            v-model="page" :max="pages" :max-pages="3" boundary-numbers color="grey-2" active-color="accent"
                        />
                        
                        <div class="flex items-center grid-gap-025">
                        
                            <q-btn v-if="hideBody && !recMove" icon="far fa-eye-slash" color="sx-blue" @click="hideBody=false; seeBody=[];">
                                <q-tooltip>Turn off record body toggle</q-tooltip>
                            </q-btn>
                            
                            <template v-if="!recMove">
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
                                    <q-tooltip>Records menu</q-tooltip>
                                    <q-menu id="records-menu" class="fw-500 fs-08">
                                        <q-list>
                                            <q-item clickable @click="recMove=true" class="flex items-center">
                                                <i class="text-sx-dark-blue fs-12 far fa-check-square q-mr-sm"></i>
                                                Move records
                                            </q-item>
                                            <q-item clickable @click="recSign(true)" v-if="supervisor && records.length" class="flex items-center">
                                                <i class="text-sx-dark-blue fs-12 far fa-file-signature q-mr-sm"></i>
                                                Sign all
                                                <q-tooltip>Sign all unsigned records record</q-tooltip>
                                            </q-item>
                                            <q-item clickable @click="hideBody=!hideBody" class="flex items-center">
                                                <i class="text-sx-dark-blue fs-12 far fa-eye-slash q-mr-sm"></i>
                                                Toggle record content
                                                <q-tooltip>Toggle full record X label only</q-tooltip>
                                            </q-item>
                                        </q-list>
                                    </q-menu>
                                </q-btn>

                                <notebook-search
                                    :project="lproject" :collection="collection"
                                    @search-select="search"
                                ></notebook-search>
                            </template>
                        </div>
                    </div>

                    <div v-if="recMove" class="flex justify-between q-mt-sm items-center grid-gap-025 q-pt-sm" style="border-top: solid white 1px">
                        <div class="flex grid-gap-025">
                            <q-btn color="sx-dark-green" icon="far fa-check-square" @click="recSelected=[...recIds]">
                                <q-tooltip>Select all</q-tooltip>
                            </q-btn>
                            
                            <q-btn color="secondary" icon="far fa-square" @click="recSelected=[]">
                                <q-tooltip>Select none</q-tooltip>
                            </q-btn>
                            
                            <q-btn color="warning" icon="fas fa-question">
                                <q-tooltip>Select records and then click on the destination collection in the Collection tree or Drag & drop single records to collection</q-tooltip>
                            </q-btn>
                        </div>

                        <div class="flex grid-gap-025">
                            <q-btn @click="hideBody=true; " v-if="!hideBody" icon="far fa-eye-slash" color="sx-dark-gray">
                                <q-tooltip>Toggle full record X label only</q-tooltip>
                            </q-btn>

                            <q-btn @click="hideBody=false; " v-else icon="far fa-eye-slash" color="sx-blue">
                                <q-tooltip>Toggle full record X label only</q-tooltip>
                            </q-btn>

                            <q-btn color="sx-dark-gray" class="q-px-sm fs-08 fw-600" size="sm">
                                <i class="far fa-list-alt fs-12"></i>
                                <span class="q-pl-sm fs-12">{{ recSelected.length }}</span>
                                <q-tooltip>Selected records</q-tooltip>
                            </q-btn>
                            
                            <q-btn color="negative" icon="fa fa-times" @click="recMove=false;recSelected=[]">
                                <q-tooltip>Cancel selection</q-tooltip>
                            </q-btn>
                        </div>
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
            
                <div id="timeline" color="sx-dark-green" class="d-grid q-mt-lg full-width" ref="timeline" style="max-width: 100%">

                    <div class="d-grid grid-gap-05 timeline-record-wrapper"
                        v-for="(rec, idx) in records"
                        ref="timelineEntryRefs"
                    >
                        <div
                            class="flex column no-wrap items-center justify-center grid-gap-025 full-width" style="margin-top: -1rem"
                        >
                            <q-checkbox size="xl" 
                                dense
                                checked-icon="fas fa-check-square"
                                unchecked-icon="far fa-square"
                                color="sx-dark-green"
                                v-if="recMove" 
                                :model-value="recSelected.includes(rec.id)" 
                                @update:model-value="selectRecord(rec.id)">
                            </q-checkbox>

                            <div v-if="hideBody">
                                <q-btn
                                    flat dense round icon="far fa-chevron-circle-down" class="see-body-toggle" color="sx-dark-blue"
                                    :class='{"see-body": !seeBody.includes(rec.id) && hideBody}' @click="seeBodyToggle(rec.id)"
                                />

                                <q-tooltip>
                                    Toggle record content
                                </q-tooltip>
                            </div>
                            <i class="far fa-dot-circle fs-15 q-pa-xs text-sx-dark-green" v-if="!recMove && !hideBody"></i>
                            <div class="full-height q-mb-lg timeline-record-border"></div>
                        </div>
                        
                        <div
                            class="relative-position q-px-lg timeline-record q-py-md q-mb-md"
                        >
                            <div class="fs-07 fw-600 text-sx-light-black flex grid-gap-05 items-center"
                                :draggable="recMove" style="margin-right: 120px"
                                @dragstart="dragStart($event, rec)" @dragMove="dragOver" :class="{'cursor-grab': recMove}"
                            >
                                <div>
                                    <i class="far fa-calendar-alt q-mr-xs"></i>
                                    {{new Date(rec.latest.created).toLocaleString()}}
                                </div>
                                
                                <div class="flex items-center grid-gap-025">
                                    <a :href="collections.collectionMap[rec.collection].url" v-if="collection === null && rec.collection" @click.prevent="collection=rec.collection">
                                        <q-chip size="sm" color="primary" class="text-sx-white items-center lh-1 q-ma-none ">
                                            <i class="far fa-copy q-mr-xs"></i>
                                            {{collections.collectionMap[rec.collection].name}}
                                        </q-chip>
                                        <q-tooltip>Collection</q-tooltip>
                                    </a>
                                    
                                    <q-chip size="sm" color="primary" class="q-ma-none text-sx-white items-center lh-1">
                                        <i class="far fa-user q-mr-xs"></i>
                                            {{rec.latest.user.fullname}}
                                    </q-chip>
                                </div>
                            </div>
                            
                            <div class="fw-600 fs-12 q-mt-sm"
                                :draggable="recMove" @dragstart="dragStart($event, rec)" @dragMove="dragOver"
                            :class="{'cursor-grab': recMove}"
                            >{{ rec.latest.label }}
                            </div>
                        
                            <record-component :record="rec" @reviseRecord="checkConcept($event)" ref="recordRefs" v-if="!hideBody || seeBody.includes(rec.id)">
                                <template #buttons-left>
                                    <q-btn dense flat v-if="rec.latest.signed_time" color="sx-blue" icon="fas fa-check-circle" class="q-px-sm">
                                        <q-tooltip>Signed by {{rec.latest.signed_by.fullname}} on {{new Date(rec.latest.signed_time).toLocaleString()}}</q-tooltip>
                                    </q-btn>
                                    <q-btn flat dense icon="far fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(rec)">
                                        <q-tooltip>Sign record</q-tooltip>
                                    </q-btn>
                                </template>
                                
                            </record-component>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        

        <q-page-sticky style="z-index: 20;" :offset="[18, 18]">
            <q-page-scroller :scroll-offset="150" :offset="[64, 0]">
                <q-btn fab icon="fas fa-chevron-up" color="sx-blue" />
            </q-page-scroller>

            <q-btn @click="checkConcept()" color="sx-dark-green" fab icon="far fa-file-plus">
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
    #notebook-breadcrumbs a{
        color: white;
        text-decoration-thickness: 1px;
    }

    .cursor-grab{
        cursor: grab;
    }

    #left-wrapper{
        width: calc(100vw - 40px);
    }

    .timeline-record-border{
        width: 1px; 
        border-left: dashed #d2d2d2 1px;
    }

    #timeline .timeline-record-wrapper:has(.q-checkbox[aria-checked='true']) .timeline-record-border{
        border-color: var(--sx-dark-green);
    }

    #timeline .timeline-record-wrapper{
        grid-template-columns: 2rem auto;
    }

    #timeline .timeline-record{
        border-top: solid var(--sx-gray) 5px;
        box-shadow: rgba(0, 0, 0, 0.05) 0px 6px 24px 0px, rgba(0, 0, 0, 0.08) 0px 0px 0px 1px;
        max-width: calc(100vw - 72px);
    }

    #timeline .timeline-record-wrapper:has(.q-checkbox[aria-checked='true']) .timeline-record{
        border-top-color: var(--sx-dark-green);
    }

    @media (min-width: 768px){
        #left-wrapper{
            width: 350px;
        }

        #timeline .timeline-record{
            max-width: calc(100vw - 446px);
        }
    }

    h4{
        line-height: 1;
    }

    .collection + .collection {
        border-top: solid #d2d2d2 1px;
    }

    .see-body{
        transform: rotate(-90deg);
    }

    .see-body-toggle{
        transition: transform .3s;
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
    import ntb from "../composables/notebook";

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

            
            const recIds = ref([]);
            const {page, pages, onPage, objectsPage} = pagination(recIds);
            onPage.value = 15;

            function getCollectionParents(){
                if(collections.value){
                    return collections.value.getCollectionParents()
                }
                return [];
            }

            const {
                checkConcept, recSign, handleConcept, getRecords, search, importChanged,
                importRef, timelineEntryRefs, recordRefs, getRecIds, collection, moveRecords,
                records, jumpToRec, addRecord, concept, recPage, editorFullscreen,
                recRevised, recAdded, recFormHide, newRecConcept, recMove, postGetRecords,
                recSelected, selectRecord, handleSelectNode, hideBody, seeBody, seeBodyToggle,
            } = ntb(
                lproject, collections, recIds, lhasConcept, recDefaults,
                page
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
                        recMove.value = false;
                        recSelected.value = [];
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

            addEventListener("popstate", event=>{
                collection.value = event?.state?.collection || null;
            });

            function dragStart(evt, rec){
                console.log(rec);
                evt.dataTransfer.setData(
                    "text/plain",
                    JSON.stringify({
                        recid: rec.id,
                    })
                );
            }

            function dragOver(evt){
                evt.preventDefault();
            }

            function drop(data, coll){
                try{
                    data = JSON.parse(data);
                    const recid = data.recid
                    if(recid){
                        moveRecords([recid], coll);
                    }
                }
                catch(e){
                    console.log(e);
                }
            }


            return {
                records, addRecord, recRevised, recAdded, notebookUrl, projectUrl,
                checkConcept, concept, recSign, lhasConcept, handleConcept,
                collection, getCollectionParents, editorFullscreen, recFormHide,
                lproject, newRecConcept, search, timelineEntryRefs, recordRefs, importChanged, importRef, recDefaults,
                page, pages, recIds, collections, recMove, recSelected, selectRecord, handleSelectNode,
                hideBody, seeBody, seeBodyToggle,
                dragStart, dragOver, drop

            }
        },
    }
</script>
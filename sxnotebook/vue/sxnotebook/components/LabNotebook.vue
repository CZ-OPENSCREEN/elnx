<template>
    <div v-bind="$attrs">        
        <div id="notebook-content" class="q-pa-md d-grid grid-md-col-5 grid-gap-1" style="row-gap: 1rem">
             <q-scroll-observer @scroll="scrollHandler" />
            
            <div id="left-wrapper">
                <!-- :collectionCount="collectionCount" -->
                <notebook-collections
                    :projectUrl="projectUrl" :project="lproject" :collection-id="collectionId"
                    ref="collections" @select-node="handleSelectNode"
                    :supervisor="supervisor" @dropCollection="drop" :contributor="contributor"
                    @update:collection="setCollection" @update:project-summary="projectSummary=$event"
                    @update:root-collection="rootCollection=$event" @sort="getRecIds(true)"
                    @filterByPerson="handleFilterByPerson" :personFilter="personFilter"
                    :highlightedCollections="highlightedCollections"
                />
                
                <div style="border: solid var(--sx-black) 2px; min-width: 300px" class="q-mt-sm" v-if="tags.length">
                    <div class="flex justify-between q-pa-xs text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                        <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                            <i class="far fa-tags"></i>
                            Tags
                        </div>
                        
                        <q-btn size="sm" icon="far fa-trash-alt" class="q-px-sm" @click="filterTag(null)" :color="tagFilters.size ? 'sx-red' : 'primary'">
                            <q-tooltip>Clear</q-tooltip>
                        </q-btn>
                    </div>

                    <div class="q-pa-xs flex grid-gap-025">
                        <q-chip v-for="tag in tags" :key="tag" :color="tagFilters.has(tag.name) ? 'sx-dark-green' : 'primary'" text-color="sx-white" clickable class="q-ma-none q-pl-sm q-pa-xs fs-08" size="sm"
                            @click="filterTag(tag.name)" :active="tagFilters.has(tag.name)" active-class="text-accent">
                            {{ tag.name }} 
                            <div class="bg-sx-white text-primary flex items-center justify-center q-ml-xs fw-600"
                                style="width: 1.2rem; height: 1.2rem; border-radius: 50%">{{ tag.count }}</div>
                        </q-chip>
                    </div>
                </div>

            </div>
            
            <div id="notebook-right" class="grid-md-col-span-4" :class="{'notebook-fullscreen': fullscreen}">
                
                <div id="notebook-breadcrumbs" class="text-sx-white bg-sx-black text-italic q-pb-xs q-pt-sm q-px-md flex items-center fw-400 fs-07 grid-gap-05">
                    <a :href="notebookUrl"><i class="text-sx-green far fa-book q-mr-sm"></i>ELN</a>
                    <span class="text-sx-gray fw-600">/</span>
                    
                    <div style="max-width: 200px" class="ellipsis">
                        <a @click.prevent="setCollection(null)" :href="projectUrl">{{ lproject.name }}</a>
                    </div>
                
                    <template v-if="collection">
                        <template v-for="parent in getCollectionParents()">
                            <span class="text-sx-gray fw-600">/</span>
                            <div>
                                <a @click.prevent="setCollection(parent.id)" :href="parent.url">{{ parent.name }}</a>
                            </div>    
                        </template>
                        <span class="text-sx-gray fw-600">/</span>
                        <div>
                            <a @click="backFromDetail" :href="collection.url" v-if="lrec">{{ collection.name }}</a>
                            <template v-else>{{ collection.name }}</template>
                        </div>
                    </template>
                </div>
                
                <q-header reveal :reveal-offset="$q.screen.gt.sm || fullscreen ? 250 : 1000" id="notebook-top" class="full-width q-pa-sm q-pl-md bg-sx-black text-sx-white grid-gap-05"
                    style="position: sticky; z-index: 10; border-top: solid white 1px;">
                    <div class="flex items-center justify-between grid-gap-05">
                        <div class="flex items-center grid-gap-1" v-if="lrec">
                            <q-btn
                                color="sx-blue" icon="far fa-arrow-left" class="q-px-sm"
                                @click="backFromDetail"
                            >
                                <q-tooltip>Go back to notebook</q-tooltip>
                            </q-btn>
                            <h4 class="q-my-none fs-12 fw-500" v-if="records.length">
                                {{ records[0].latest.label }}
                                <i class="q-ml-xs fs-07 fw-400 text-sx-gray">record detail</i>
                            </h4>
                        </div>
                
                        <div class="flex items-center grid-gap-025" v-else>
                            <div class="column q-pl-sm">
                                <div v-if="collection" class="flex no-wrap">
                                    <i class="fs-12 far fa-copy q-mr-sm"></i>
                                    <h4 class="q-my-none fs-1 fw-500">
                                        {{ collection.name }}
                                        <q-badge class="q-ml-sm bg-sx-dark-green fs-1 q-py-xs fw-500">{{ recIds.length }}
                                            <q-tooltip>Number of records</q-tooltip>
                                        </q-badge>
                                    </h4>
                                </div>
                                
                                <h4 v-else class="q-my-none fs-1 fw-500">
                                    Project: {{lproject.name}}
                                    <q-badge class="bg-sx-dark-green q-ml-sm fs-1 q-py-xs fw-500">{{ recIds.length }}
                                        <q-tooltip>Number of records</q-tooltip>
                                    </q-badge>
                                </h4>
                            </div>
                            <!-- <q-btn flat dense :icon="`fa fa-sort-numeric-down${order ? '' : '-alt'}`" @click="revSort"></q-btn> -->
                        </div>
                        
                        <q-pagination
                            v-if="pages && pages > 1"
                            v-model="page" :max="pages" :max-pages="3" boundary-numbers color="grey-2" active-color="accent"
                        />
                        
                        <div v-if="!recMove" class="flex grid-gap-025 items-center">
                            <template v-if="!lrec">
                                <q-btn v-if="hideBody" icon="far fa-eye-slash" color="negative" @click="toggleContent(); showBody=[];">
                                    <q-tooltip>Turn off record body toggle</q-tooltip>
                                </q-btn>
                                
                                <q-btn v-if="showDeleted" icon="fas fa-power-off" color="negative" @click="toggleDeleted">
                                    <q-tooltip>Turn off showing hidden records</q-tooltip>
                                </q-btn>

                                <q-btn v-if="currentCollectionRecord" icon="far fa-copy" color="negative" @click="currentCollectionRecord = false">
                                    <q-tooltip>Turn off showing only records in the current collection</q-tooltip>
                                </q-btn>

                                <q-btn v-if="fullscreen" icon="far fa-expand-wide" color="negative" @click="fullscreen=false;">
                                    <q-tooltip>Turn off Fullscreen mode</q-tooltip>
                                </q-btn>

                                <q-btn-dropdown
                                    @click="checkConcept()" split
                                    color="sx-dark-green" class="fw-600" v-if="contributor"
                                >  
                                    <q-list class="fw-600 fs-08">
                                        <q-item class="flex items-center grid-gap-05" clickable @click="collections.addCollection()" v-close-popup>
                                            <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-copy"></q-icon>
                                            Add collection
                                        </q-item>
                                        
                                        <template v-if="collection">
                                            <q-item class="flex items-center grid-gap-05" clickable @click="collections.rename(collection)" v-close-popup>
                                                <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-edit"></q-icon>
                                                Rename collection
                                            </q-item>
                                            <q-item class="flex items-center grid-gap-05" clickable @click="collections.del(collection)" v-close-popup>
                                                <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-trash"></q-icon>
                                                Delete collection
                                            </q-item>
                                            <q-item class="flex items-center grid-gap-05" clickable @click="collections.editColTags=collection" v-close-popup>
                                                <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-tag"></q-icon>
                                                Edit collection tags
                                            </q-item>

                                        </template>
                                        
                                        <q-item class="flex items-center grid-gap-05" clickable 
                                            v-if="collection"
                                            @click="collections.collSort=collection;collections.collSortItems=[...collection.children];" v-close-popup :disable="!collection.children || collection.children.length < 2">
                                            <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-sort-alt"></q-icon>
                                            <q-item-section>Sort sub-collections</q-item-section>
                                        </q-item>

                                        <!-- <q-item
                                            clickable @click="collections.collSort=rootCollection;collSortItems=[...nodes];" v-close-popup
                                        > -->
                                        <q-item class="flex items-center grid-gap-05" clickable 
                                            v-else
                                            @click="collections.collSort=rootCollection;collections.collSortItems=[...collections.nodes];" v-close-popup :disable="!collections.nodes || collections.nodes.length < 2">
                                            <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-sort-alt"></q-icon>
                                            <q-item-section>Sort collections</q-item-section>
                                        </q-item>

                                        <q-item class="flex items-center grid-gap-05 relative-position" clickable :disable="newRecConcept"
                                        @click="importRecDialog=true"
                                        >
                                            <q-icon class="fs-12 q-mr-sm¨fa-rotate-180" color="sx-dark-green" name="far fa-download"></q-icon>
                                            <q-item-section>
                                                
                                            Import records
                                            </q-item-section>
                                            
                                        </q-item>
                                       <!--  <q-item class="flex items-center grid-gap-05 relative-position" clickable :disable="newRecConcept">
                                            <q-icon class="fs-12 q-mr-sm" color="sx-dark-green" name="far fa-file-import"></q-icon>
                                            Import .mht file
                                            <input
                                                type="file" @change="importChanged" ref="importRef" accept=".mht,.mhtml"
                                                class="absolute full-width full-height" style="left: 0px; top: 0px; opacity: 0;"
                                                v-if="!newRecConcept"
                                            >
                                        </q-item> -->
                    
                                    </q-list>
                                    
                                    <template #label>
                                        <q-badge color="red" rounded floating v-if="newRecConcept"></q-badge>
                                        <i class="far fa-file-plus fs-15"></i>
                                        <!-- <span class="q-pl-sm fs-08">Record</span> -->
                                        <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
                                    </template>
                                                    
                                                    
                                </q-btn-dropdown>
                                
                                <q-btn icon="fa fa-bars" color="sx-light-black">
                                    <q-tooltip>Records menu</q-tooltip>
                                    <q-menu id="records-menu" class="fw-500 fs-08">
                                        <q-list>
                                            <!-- <q-item clickable @click="revSort" class="flex items-center">
                                                <i class="text-sx-dark-blue fs-12 far q-mr-sm" :class="`fa-sort-numeric-down${order ? '' : '-alt'}`"></i>
                                                Reverse record order
                                                <q-tooltip>Sorted from {{order  ? 'newest to oldest' : 'oldest to newest'}}</q-tooltip>
                                            </q-item> -->

                                            <q-item class="bg-sx-light-gray">
                                                <q-item-section>
                                                    <q-item-label class="text-sx-black" overline>Records order</q-item-label>
                                                    <q-item-label>
                                                        <q-btn-toggle
                                                            v-model="sortBy"
                                                            toggle-color="sx-dark-green"
                                                            color="sx-light-black"
                                                            size="0.7rem"
                                                            padding="0.25rem 0.5rem"
                                                            dense
                                                            :options="[
                                                                {   
                                                                    label: 'Default',
                                                                    value: 'default',
                                                                },
                                                                {   
                                                                    label: 'Created',
                                                                    value: 'created',
                                                                },
                                                                {   
                                                                    label: 'Modified',
                                                                    value: 'modified',
                                                                },
                                                            ]"
                                                        />
                                                        <q-btn dense flat @click="revSort" color="primary" size="1.2rem">
                                                            <i
                                                                class="text-sx-black far q-px-xs"
                                                                :class="`fa-sort-numeric-down${order ? '' : '-alt'}`"
                                                            />
                                                            <q-tooltip>Sorted from {{order  ? 'newest to oldest' : 'oldest to newest'}}</q-tooltip>
                                                        </q-btn>
                                                    </q-item-label>
                                                </q-item-section>
                                            </q-item>
                                            <template v-for="i in recordsMenuItems" :key="i.label">
                                                <q-item v-if="i.test === true || i.test === undefined"
                                                    v-close-popup clickable @click="i.click()" class="flex items-center"
                                                >
                                                    <i class="text-sx-dark-blue fs-12 q-mr-sm far" :class="`fa-${i.icon}`"></i>
                                                    {{i.label}}
                                                    <q-tooltip v-if="i.tooltip">{{i.tooltip}}</q-tooltip>
                                                </q-item>
                                            </template>
                                           <!-- <q-item v-close-popup clickable class="flex items-center" :href="exportUrl">
                                                <i class="text-sx-dark-blue fs-12 far fa-download q-mr-sm"></i>
                                                Archive notebook
                                            </q-item> -->
                                        </q-list>
                                    </q-menu>
                                </q-btn>
                            </template>
                
                            <notebook-search
                                :project="lproject" :collection="collection"
                                @search-select="search"
                            ></notebook-search>
                        </div>
                    </div>

                    <div v-if="collection && collection.tags.length" class="q-mt-sm q-pa-xs q-pt-sm flex grid-gap-025" style="border-top: solid gray 1px">
                        <q-chip v-for="tag in collection.tags" :key="tag" color="sx-white" clickable text-color="primary" dense class="q-ma-none q-pa-sm fs-08" size="sm">
                            <i class="fas fa-tag q-mr-xs fs-07"></i>
                            {{ tag }}
                        </q-chip>
                    </div>
                
                    <div v-if="recMove" class="flex justify-between q-mt-sm items-center grid-gap-025 q-pt-sm" style="border-top: solid var(--sx-dark-gray) 1px">
                        <div class="flex grid-gap-025">
                            <q-btn color="sx-dark-green" icon="far fa-check-square" @click="recSelected=[...recIds]">
                                <q-tooltip>Select all</q-tooltip>
                            </q-btn>
                            
                            <q-btn color="secondary" icon="far fa-square" @click="recSelected=[]">
                                <q-tooltip>Select none</q-tooltip>
                            </q-btn>
                
                            <q-btn @click="hideBody=true; " v-if="!hideBody" icon="far fa-eye-slash" color="sx-dark-gray">
                                <q-tooltip>Toggle full record X label only</q-tooltip>
                            </q-btn>
                
                            <q-btn @click="hideBody=false; " v-else icon="far fa-eye-slash" color="sx-blue">
                                <q-tooltip>Toggle full record X label only</q-tooltip>
                            </q-btn>
                        </div>
                
                        <div class="flex grid-gap-025">
                            <q-btn color="sx-dark-gray" class="q-px-sm fs-08 fw-600" size="sm">
                                <i class="far fa-list-alt fs-12"></i>
                                <span class="q-pl-sm fs-12">{{ recSelected.length }}</span>
                                <q-tooltip>Selected records</q-tooltip>
                            </q-btn>
                
                            <q-btn color="warning" icon="fas fa-question">
                                <q-tooltip>Select records and then click on the destination collection in the Collection tree or Drag & drop single records to collection</q-tooltip>
                            </q-btn>
                            
                            <q-btn color="negative" icon="fa fa-times" @click="recMove=false;recSelected=[]">
                                <q-tooltip>Cancel selection</q-tooltip>
                            </q-btn>
                        </div>
                    </div>
                    
                </q-header>

                <q-dialog persistent :model-value="addRecord!==false" full-width full-height @hide="recFormHide" :seamless="editorFullscreen" allow-focus-outside>

                    <q-card class="bg-sx-light-gray" >
                        <record-form
                            @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                            @added="recAdded" @revised="recRevised" @editor-fullscreen="editorFullscreen=$event"
                            class="q-pa-md" :concept="concept" :conceptScrollTo="conceptScrollTo" @update:concept="updateConcept" :defaults="recDefaults"
                            :project="lproject" :collection="collection" v-bind="$attrs"
                        />
                            <!-- :record-lock-duration="recordLockDuration" :ffmpeg="ffmpeg" :form="form" -->
                    </q-card>
                </q-dialog>
            
                <div v-if="records.length" id="notebook-entries" class="d-grid q-pt-lg full-width" style="max-width: 100%" ref="entriesRef"
                    @error.native.capture="handleError">
                    <div class="d-grid grid-gap-05 notebook-entry"
                        v-for="(rec, idx) in records"
                        :key="`${rec.id}_${rec.latest.id}_${rec.has_concept}`"
                    >
                        <div
                            class="notebook-entry-left flex column no-wrap items-center justify-center grid-gap-025 full-width" style="margin-top: -0.5rem"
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
                                    flat dense round icon="far fa-chevron-circle-down" class="show-body-toggle" color="sx-dark-blue"
                                    :class='{"show-body": !showBody.includes(rec.id) && hideBody}' @click="showBodyToggle(rec.id)"
                                />

                                <q-tooltip>
                                    Toggle record content
                                </q-tooltip>
                            </div>
                            <i class="far fa-file-alt fs-12 q-pa-xs text-sx-dark-gray" v-if="!recMove && !hideBody"></i>
                            <div class="full-height q-mb-md notebook-entry-border"></div>
                        </div>
                        <record-wrapper
                            :rec="rec" :rec-move="recMove" :hide-body="hideBody" :project="lproject"
                            :show-body="showBody" :collection="collection" @update:collection="setCollection"
                            :collection-map="collections?.collectionMap" :supervisor="supervisor" :contributor="contributor"
                            @reviseRecord="(rec, evt) => checkConcept(rec, true, evt)" ref="recordRefs"
                            @sign="recSign" @deleteRecord="deleteRecord" @dragend="dragEnd" @toggleTag="filterTag" :tag-filters="tagFilters"
                            @refresh="refreshRecord(rec)" @record-detail="gotoRecDetail" :zenodo-export="zenodoExport"
                        />
                        <!-- :view-only="lrec !== null" -->
                    </div>
                </div>
                <div v-else class="sx-hint flex items-center q-mt-sm q-pa-md q-pl-md fs-1 grid-gap-05">
                    <i class="fas fa-info-circle q-mr-xs fs-2"></i>
                    There are no records here.
                    <div v-if="contributor" class="flex grid-gap-1 items-center">
                        You can add one here
                        <q-btn @click="checkConcept()"
                            color="sx-dark-green" unelevated dense 
                            size="sm" padding="sm" icon="far fa-file-plus" 
                            label="Add new record" class="fs-08">
                        </q-btn>
                    </div>
                </div>
            </div>
        </div>

        <!-- <q-dialog v-model="prefDialog" persistent>
            <q-card>
                <q-card-section>
                    <preference-settings ref="prefRef"></preference-settings>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn label="Close" color="secondary" @click="prefDialog=false"></q-btn>
                    <q-btn label="Save" color="accent" @click="savePref"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog> -->
        

        <!-- <q-page-scroller class="notebook-button" :scroll-offset="150" :offset="contributor ? [82, 18] : [18, 18]">
            <q-btn fab icon="fas fa-chevron-up" color="sx-blue" />
        </q-page-scroller> -->

        <!-- <q-page-sticky class="notebook-button" style="z-index: 20;" :offset="[18, 18]" v-if="contributor">
            <q-btn @click="checkConcept()" color="sx-dark-green" fab icon="far fa-file-plus">
                <q-badge color="red" rounded floating v-if="newRecConcept"></q-badge>
                <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
            </q-btn>
        </q-page-sticky> -->
        <import-notebooks :project="project" :collection="collection"
            v-model="importRecDialog" @submitted="importRecDialog=false"
        />
    </div>
    <q-dialog v-model="showArchiveDialog">
        <q-card style="min-width: 300px">
            <q-card-section>
                <div class="text-h6">Choose Archive Format</div>
            </q-card-section>
            <q-card-section class="q-pt-none">
                <div class="column gap-2">
                    <q-btn 
                        color="secondary" 
                        label="ZIP" 
                        @click="confirmArchive('zip')"
                        class="q-mb-sm"
                    />
                    <q-btn 
                        color="secondary" 
                        label="ELN" 
                        @click="confirmArchive('eln')"
                    />
                </div>
            </q-card-section>
            <q-card-actions align="right">
                <q-btn flat label="Cancel" color="primary" @click="showArchiveDialog = false" />
            </q-card-actions>
        </q-card>
    </q-dialog>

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

    #collections-tree .q-tree__node-header, #coll-sort-dialog .node{
        padding: 0.25rem;
        padding-left: 0.5rem;
        background-color: var(--sx-light-gray);
    }

    #collections-tree .q-tree__node{
        padding-bottom: 0px;
    }

    @media print {
        html:has(#notebook-content) header, html:has(#notebook-content) .q-footer, #records-menu{
            display: none;
        }

        #notebook-entries .notebook-entry-right{
            width: 100%;
            padding: 0.5rem !important;
        }

        #notebook-entries{
            padding-top: 0px !important;
        }

        .q-page-container{
            padding-top: 0px !important;
        }
    }

    #notebook-right.notebook-fullscreen .notebook-entry-right{
        max-width: none;
        padding-top: 0rem;
    }

    #notebook-right.notebook-fullscreen .notebook-entry-header, #notebook-right.notebook-fullscreen .notebook-entry-files{
        display: none;
    }
</style>

<style scoped>

    #notebook-right.notebook-fullscreen{
        z-index: 2001;
        background-color: white;
        position: absolute;
        height: max-content;
        min-height: calc(100vh - 48px);
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
    }

    #notebook-right.notebook-fullscreen #notebook-entries{
        padding: 1.5rem 1rem;
    }

    #notebook-right #notebook-top{
        top: 3rem;
    }

    #notebook-right.notebook-fullscreen #notebook-top{
        top: 0rem;
    }

    #notebook-right.notebook-fullscreen #notebook-breadcrumbs{
        display: none;
    }

    @media print {
        #left-wrapper, #notebook-top, #notebook-breadcrumbs, .notebook-button, .notebook-entry-left{
            display: none;
        }

        .notebook-entry{
            display: block;
            padding: 0rem;
        }

        #notebook-entries{
            grid-gap: 0rem;
            margin-top: 0rem;
        }
    }

    #notebook-breadcrumbs a{
        color: white;
        text-decoration-thickness: 1px;
    }

    @media (max-width: 767px){
        #left-wrapper{
            width: calc(100vw - 40px);
        }
    }


    .notebook-entry-border{
        width: 1px; 
        border-left: dashed #d2d2d2 1px;
    }

    #notebook-entries .notebook-entry:has(.q-checkbox[aria-checked='true']) .notebook-entry-border{
        border-color: var(--sx-dark-green);
    }

    #notebook-entries .notebook-entry{
        grid-template-columns: 2rem auto;
    }

    #notebook-entries .notebook-entry:has(.q-checkbox[aria-checked='true']) .notebook-entry-right{
        border-top-color: var(--sx-dark-green);
    }

    @media (min-width: 768px){
        #left-wrapper{
            min-width: 350px;
        }
    }

    h4{
        line-height: 1;
    }

    .collection + .collection {
        border-top: solid #d2d2d2 1px;
    }

    .show-body{
        transform: rotate(-90deg);
    }

    .show-body-toggle{
        transition: transform .3s;
    }

</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch, nextTick, provide, inject, onUpdated} from "vue";
    import {Notify, scroll} from "quasar";
    import {pagination} from "@maddogcz/pagination";
    import {urls} from "@screenx/core/utils";
    import RecordForm from "./RecordForm";
    import RecordWrapper from "./RecordWrapper";
    import NotebookSearch from "./NotebookSearch";
    import NotebookCollections from "./NotebookCollections";
    import ntb from "../composables/notebook";
    import PreferenceSettings from "./PreferenceSettings";
    import {getSettings} from "./utils";
    import {archiveNotebooks} from "../utils";
    import ImportNotebooks from "./ImportNotebooks";

    import "@screenx/core/prism/prism.css";
    import ps from "@screenx/core/prism/prism.js";
    // import AddRecordFab from "./AddRecordFab";

    export default {
        components: {
            RecordForm, NotebookSearch, NotebookCollections,
            RecordWrapper, PreferenceSettings, ImportNotebooks //, AddRecordFab
        },
        props: [
// <<<<<<< HEAD
            "project", "collectionId", /*"collectionCount",*/ "contributor", "zenodoExport",
            "supervisor", "hasConcept", "record", "recordVersion", // "ffmpeg", "recordLockDuration", "form",
// =======
//             "project", "collectionId", /*"collectionCount",*/ "contributor", "zenodoExport",
//             "form", "supervisor", "hasConcept", "record", "recordVersion", "ffmpeg",
// >>>>>>> master
        ],
        setup(props){
            const {project, collectionId, hasConcept, record, recordVersion, contributor, supervisor} = toRefs(props);
            const lrec = ref(record.value || null);
            const lrecVersion = ref(recordVersion.value || null);
            // const colId = ref(collectionId.value);
            const lhasConcept = ref(hasConcept.value);
            const lproject = ref(project.value);
            const recDefaults = ref(null);
            const projectSummary = ref(null);
            const rootCollection = ref(null);

            const projectUrl = ref("");
            const notebookUrl = ref("");
            const exportUrl = ref("");
            const collections = ref(null);
            const fullscreen = ref(false);
            const settings = ref({});
            
            // getSettings().then(res=>{
            //     settings.value = res;
            // });
            // provide("settings", settings);
            
            urls([
                ["notebook:project", [lproject.value.id]],
                ["notebooks:browse"],
                ["notebooks:export"]
            ]).then(([purl, nurl, eurl])=>{
                projectUrl.value = purl;
                notebookUrl.value = nurl;
                exportUrl.value = `${eurl}?ids=${lproject.value.id}`
            });

            const recIds = ref([]);
            const {page, pages, onPage, objectsPage, sort} = pagination(recIds);
            const order = ref(false);
            function revSort(){
                order.value = !order.value;
                sort(null, order.value);
            }
            onPage.value = 15;


            function getCollectionParents(){
                if(collections.value){
                    return collections.value.getCollectionParents()
                }
                return [];
            }

            const {
                checkConcept, recSign, updateConcept, getRecords, search, /*importChanged,
                importRef,*/ recordRefs, getRecIds, collection, moveRecords,
                records, /*jumpToRec,*/ addRecord, concept, conceptScrollTo, recPage, editorFullscreen,
                recRevised, recAdded, recFormHide, newRecConcept, recMove, /*postGetRecords,*/
                recSelected, selectRecord, handleSelectNode, hideBody, showBody, showBodyToggle,
                deleteRecord, showDeleted, toggleDeleted, setCollection,
                tags, tagFilters, filterTag, currentCollectionRecord, sortBy, refreshRecord,
                filterPerson, personFilter, highlightedCollections
            } = ntb(
                lproject, collections, recIds, lhasConcept, recDefaults,
                page, onPage, objectsPage, lrec, lrecVersion, projectSummary, rootCollection
            )

            const {addFab} = inject("fab");
            const bttShow = ref(false);
            const btt = ref({
                show: bttShow,
                props: {
                    icon: "fas fa-chevron-up",
                    color: "sx-blue",
                    onClick(){
                        scroll.setVerticalScrollPosition(
                            scroll.getScrollTarget(document.body), 0, 100
                        );
                    }
                }
            });
            addFab("notebook-goto-top", btt)
            // const addRecBadge = computed(function())
            const addRecBtn = ref({
                props:{
                    color: "sx-dark-green",
                    icon: "far fa-file-plus",
                    onClick(){checkConcept()},
                },
                show: contributor,
                badge: computed(function(){
                    return newRecConcept.value ? {
                        props: {
                            color: "red",
                            rounded: true
                        }
                    } : null;
                }),
                tooltip: computed(function(){
                    return `Add record${newRecConcept.value ? ` (has concept)` : ''}`;
                })
                
            });
            addFab(
                "notebook-addrec",
                addRecBtn,
                // ref({
                //     concept: newRecConcept, onClick(){checkConcept()}, show: contributor
                // }),
                // contributor, null, AddRecordFab
            );
            function scrollHandler({position}){
                if(position.top >= 150){
                    bttShow.value = true;
                }
                else{
                    bttShow.value = false;
                }
            }


            watch(objectsPage, async function(val, oldVal){
                records.value = await getRecords(val);
                if(val.length == 1 && lrecVersion.value && lrecVersion.value !== true){
                    await nextTick();
                    recordRefs.value[0].showVersion(lrecVersion.value);
                }
            });

            const initWatcher = watch(collection, async function(val){
                if(val !== false){
                    if(lrec.value){
                        recIds.value = [lrec.value];
                    }
                    else{
                        recIds.value = await getRecIds();
                    }
                    initWatcher();
                }
            }, {immediate: true});

            addEventListener("popstate", async event=>{
                if(event.state){
                    if(event.state.record){
                        const rec = event.state.record;
                        recIds.value = [rec];
                        lrec.value = rec;
                        lrecVersion.value = true;
                    }
                    else{
                        collection.value = event.state?.collection || null;
                        getRecIds(true);
                    }
                }
                else{
                    if(record.value){
                        lrec.value = record.value;
                        recIds.value = [record.value];
                        lrecVersion.value = true;
                    }
                    else{
                        collection.value = collectionId.value || null;
                        getRecIds(true);
                    }
                }

            });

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

            function handleFilterByPerson(person){
                filterPerson(person);
            }

            function print(){
                window.print();
            }

            async function backFromDetail(){
                const col = collection.value?.id || null ;
                const rec_id = lrec.value;
                search({
                    rec_id,
                    latest: true,
                    collection_id: col,
                });
            }

            function dragEnd(){
                collections.value.dragEnd();
            }

            watch(fullscreen, async function(val){
                if(val){
                    window.addEventListener("keydown", fullscreenControl);
                }
                else{
                    window.removeEventListener("keydown", fullscreenControl);
                }
            });

            function fullscreenControl(evt){
                switch(evt.key){
                    case "ArrowLeft":
                        window.scrollBy({top: -window.innerHeight/4, behavior: "smooth"});
                        break;
                    case "ArrowRight":
                        window.scrollBy({top: window.innerHeight/4, behavior: "smooth"});
                        break;
                    case "Escape":
                        fullscreen.value = false;
                        break;
                }
            }

            // fallback for cases when some images just wont load the first time
            const entriesRef = ref(null);
            watch(entriesRef, function(val){
                if(!val){
                    return;
                }
                val.addEventListener("error", function(evt){
                    if(evt.target.nodeName == "IMG"){
                        let retryCount = 0;
                        const match = evt.target.src.match(/^(.*)\?retry=(\d)$/);
                        let src = evt.target.src;
                        if(match){
                            const [_, s, r] = match;
                            retryCount = parseInt(r);
                            if(retryCount >= 5){
                                return;
                            }
                            src = s;
                        }
                        setTimeout(function(){
                            console.log("retry");
                            evt.target.src = `${src}?retry=${++retryCount}`;
                        }, 300);
                    }
                }, true);
            });

            function toggleContent(){
                hideBody.value=!hideBody.value;
                window.localStorage.setItem("screenxNotebook.hideBody", JSON.stringify(hideBody.value));
            }

            const showArchiveDialog = ref(false)

            function confirmArchive(format) {
                showArchiveDialog.value = false
                archiveNotebooks([project.value.pk], format)
            }

            const recordsMenuItems = computed(function(){


                return [
                    {test: contributor.value, icon: "power-off", label: `${showDeleted.value ? "Hide" : "Show"} hidden`, click(){toggleDeleted()}},
                    {click(){currentCollectionRecord.value=!currentCollectionRecord.value}, icon: "copy", label: "Current collection records", tooltip: "Show only records assigned specifically to the current collection, not to its subcollections"},
                    {click(){recMove.value=true}, test: contributor.value, label: "Move records", icon: "check-square"},
                    {test: contributor.value, click(){collections.value.sortCol= collection.value || rootCollection.value}, icon: "sort-shapes-up", label: "Custom record sort"},
                    {click(){toggleContent()}, icon: "eye-slash", label: "Toggle record content", tooltip: "Toggle full record X label only"},
                    {click(){recSign(true)}, test: supervisor.value && records.value.length, label: "Sign all", tooltip: "Sign all unsigned records record", icon: "file-signature"},
                    {click(){fullscreen.value=!fullscreen.value}, label: "Fullscreen mode", icon: "expand-wide"},
                    // {click(){prefDialog.value=true}, label: "Edit preferences", icon: "sliders-h"},
                    {click(){print()}, icon: "print", label: "Print notebook"},
                    {click(){showArchiveDialog.value = true}, icon: "download", label: "Archive notebook"},
                ]
            })

            async function gotoRecDetail(rec){
                recIds.value = [rec.pk];
                lrec.value = rec.pk;
                lrecVersion.value = true;
                window.history.pushState(
                    {record: rec.id}, null,
                    await urls("notebook:record", [project.value.id, rec.id, "latest"])
                );
            }

            const importRecDialog = ref(false);

            onUpdated(ps.highlightAll);

            return {
                records, addRecord, recRevised, recAdded, notebookUrl, projectUrl, exportUrl,
                checkConcept, concept, conceptScrollTo, recSign, lhasConcept, updateConcept, setCollection,
                collection, getCollectionParents, editorFullscreen, recFormHide,
                lproject, newRecConcept, search, recordRefs, /*importChanged, importRef,*/ recDefaults,
                page, pages, recIds, collections, recMove, recSelected, selectRecord, handleSelectNode,
                hideBody, showBody, showBodyToggle, backFromDetail, lrec, dragEnd,
                drop, order, revSort, print, deleteRecord, showDeleted, toggleDeleted, // dragStart, dragOver
                tags, tagFilters, filterTag, currentCollectionRecord, projectSummary, rootCollection, fullscreen,
                sortBy, getRecIds, refreshRecord, entriesRef, recordsMenuItems, toggleContent, gotoRecDetail, importRecDialog,
                scrollHandler, showArchiveDialog, confirmArchive, handleFilterByPerson, personFilter, highlightedCollections
                // prefDialog, prefRef, savePref,
            }
        },
    }
</script>

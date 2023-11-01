<template>
    <div>
        <div class="bg-sx-light-gray q-py-sm" style="border-bottom: solid var(--sx-light-black) 2px;">
            <div class="flex q-px-lg justify-between items-center grid-gap-05">
                <div class="flex items-center fw-500 fs-08 grid-gap-05 q-pt-sm">
                    <div class="flex items-center grid-gap-01">
                        <i class="fas fa-book q-mr-sm"></i>
                        <a :href="notebookUrl">Lab notebook</a>
                    </div>
                    <span class="text-sx-dark-gray fw-600">/</span>
                    <div>
                        <a @click.prevent="setCollection(null)" :href="projectUrl">{{ lproject.name }}</a>
                    </div>

                    <template v-if="collection">
                        <template v-for="parent in getCollectionParents()">
                            <span class="text-sx-dark-gray fw-600">/</span>
                            <div>
                                <a @click.prevent="setCollection(parent.id)" :href="parent.url">{{ parent.name }}</a>
                            </div>    
                        </template>
                        <span class="text-sx-dark-gray fw-600">/</span>
                        <div>
                            {{ collection.name }}
                        </div>
                    </template>
                </div>
                <notebook-search :project="lproject" :collection="collection"></notebook-search>
            </div>
        </div>
        
        <div class="q-pa-md d-grid grid-md-col-5 grid-gap-15" style="row-gap: 1rem">
            <div>
                <div style="border: solid var(--sx-black) 2px; min-width: 300px">
                    <div class="flex justify-between q-pa-xs text-sx-white bg-sx-black items-center" style="border-bottom: solid #d2d2d2 1px;">
                        <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                            <i class="far fa-copy"></i>
                            Collections
                            <div class="sx-count fs-08 bg-sx-white text-sx-black">{{ collections.length }}</div>
                        </div>
                        
                        <q-btn @click="addCollection" color="sx-green" circle size="sm" icon="fas fa-plus" class="q-px-sm">
                            <!-- <q-icon name="fas fa-plus-square q-mr-sm fs-1" color="sx-green"></q-icon>
                            <span class="fs-07">Collection</span> -->
                            <q-tooltip>
                                Add collection
                            </q-tooltip>
                        </q-btn>                
                    </div>
                    
                    <q-tree
                        id="collections-tree"
                        :nodes="nodes" node-key="id" label-key="name" v-model:expanded="nodesExpanded"
                        @lazy-load="getChildren" v-model:selected="selectedNode"
                        icon="fas fa-chevron-circle-right" class="fs-08 q-pa-xs" selected-color="white"
                        default-expand-all @update:selected="nodeSelected"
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
                <div class="q-pl-sm">
                    <template v-if="collection">
                        <h4 class="q-my-none fs-12 fw-500">
                            <i class="far fa-copy q-mr-sm"></i>
                            {{ collection.name }}
                        </h4>
                        <a @click.prevent="setCollection(null)" :href="projectUrl" class="q-my-sm fs-08 fw-500 text-italic">Project: {{lproject.name}}</a>
                    </template>
                    
                    <h4 v-else class="q-my-none fs-12 fw-500">
                        Project: {{lproject.name}}
                    </h4>
                </div>
                
                <!-- <div class="q-mt-md text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div> -->
                
                <div class="q-mt-sm">
                    
                    <div class="q-py-xs q-px-md fs-1 bg-sx-black flex items-center grid-gap-05 grid-md-col-span-2">
                        <div class="fw-400 text-sx-white fs-12 q-pr-sm">
                            <i class="far fa-users"></i>
                        </div>
                        <q-chip class="q-ma-none fs-08" size="sm" color="white" v-for="r in lproject.roles">
                            <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                            {{ r.user.fullname }}
                        </q-chip>
                    </div>
                    
                    <div class="q-pt-md q-pb-sm q-px-lg fs-08 text-italic fw-400 bg-sx-light-gray" style="border: solid #d2d2d2 1px">
                        {{ lproject.description }}
                        
                        <div class="flex items-center bg-sx-light-gray q-mt-xs">
                            <i class="fas fa-info-circle fs-15 q-mr-xs text-sx-black"></i>
                            <q-chip size="sm" color="sx-green" class="text-sx-white fs-07">
                                <i class="far fa-file-plus q-mr-xs"></i>
                                Created {{ new Date(lproject.created).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="lproject.edited" size="sm" color="sx-blue" class="text-sx-white fs-07">
                                <i class="far fa-edit q-mr-xs"></i>
                                Edited
                                {{ new Date(lproject.edited).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="lproject.signed" size="sm" color="sx-black" class="text-sx-white fs-07">
                                <i class="far fa-file-signature q-mr-xs"></i>
                                Signed
                                {{ new Date(lproject.signed).toLocaleString() }}
                            </q-chip>
                        </div>
                    </div>
                </div>

                <div class="full-width flex justify-between q-mt-md q-pa-sm q-pl-md bg-sx-black text-sx-white" 
                    style="position: sticky; top: 3rem; z-index: 10; border-top: solid white 1px;">
                    <div class="flex">
                        <div class="sx-title fs-1 grid-gap-05 fw-400">
                            <i class="fal fa-list-alt fs-15"></i>
                            Records
                            <div class="sx-count bg-sx-light-gray text-sx-black fs-08" style="line-height: 1">{{ records.length }}</div>
                        </div>
                    </div>

                    <div class="flex items-center grid-gap-025">
                        <q-btn @click="recSign(true)" v-if="supervisor && records.length" color="sx-blue" class="q-pl-sm fs-08 fw-600" size="sm">
                            <i class="far fa-file-signature fs-12"></i>
                            <span class="q-pl-sm fs-08">Sign all</span>
                            <q-tooltip>Sign all unsigned records record</q-tooltip>
                        </q-btn>
                        <q-btn @click="checkConcept()" color="sx-green" size="sm" class="q-pl-sm fw-600">
                            <q-badge color="red" rounded floating v-if="newRecConcept"></q-badge>
                            <i class="fas fa-plus-square fs-15"></i>
                            <span class="q-pl-sm fs-08">Record</span>
                            <q-tooltip>Add record<template v-if="newRecConcept"> (has concept)</template></q-tooltip>
                        </q-btn>
                    </div>
                    
                </div>

                <q-dialog persistent :model-value="addRecord!==false" full-width @hide="recFormHide" :seamless="editorFullscreen">

                    <q-card class="bg-sx-light-gray" style="max-width: 1024px !important">
                        <record-form
                            @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                            @added="recAdded" @revised="recRevised" @editor-fullscreen="editorFullscreen=$event"
                            :addRecord="addRecord"
                            class="q-pa-md" :concept="concept" @concept="handleConcept"
                            :form="form" :project="lproject" :collection="collection"

                        ></record-form>
                    </q-card>
                </q-dialog>
            
                <q-timeline id="timeline" color="accent" class="q-mt-lg q-pl-md full-width">

                    <q-timeline-entry
                        v-for="rec in records"
                        :title="rec.latest.label"
                        :subtitle="new Date(rec.latest.created).toLocaleString()"
                        icon="far fa-text"
                    >

                        <record-component :record="rec" @reviseRecord="checkConcept($event)">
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
        background-color: var(--sx-green);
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

    .collection + .collection {
        border-top: solid #d2d2d2 1px;
    }

</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch} from "vue";
    import {Dialog, Cookies, Notify} from "quasar";
    import {hasKey, keySort, urls} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordForm from "./RecordForm";
    import RecordComponent from "./RecordComponent";
    import NotebookSearch from "./NotebookSearch";
    import {collectionTree} from "./composables";

    export default {
        components: {
            RecordForm, RecordComponent, DialogHeader, NotebookSearch
        },
        props: [
            "project", "collectionId", "collections",
            "form", "supervisor", "hasConcept"
        ],
        setup(props){
            const {project, collectionId, hasConcept, collections} = toRefs(props);
            const lhasConcept = ref(hasConcept.value);
            const lproject = ref(project.value);

            const projectUrl = ref("");
            urls("notebook:project", [lproject.value.id]).then(purl=>{
                    projectUrl.value = purl;
            });

            const notebookUrl = ref("");
            urls("notebook:notebook").then((nurl)=>{
                    notebookUrl.value = nurl;
            });
            
            // const entries = ref([...initRecords.value]);
            const records = ref([]);
            const addRecord = ref(false);
            const concept = ref(null);

            async function checkConcept(rec=null){
                const params = {};
                if(rec){
                    params["record"] = rec.id;
                }
                else{
                    params.project = lproject.value.id;
                    params.collection = collection.value?.id;
                }
                const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
                concept.value = res.result;
                addRecord.value = rec || true;
            }

            async function _recSign(rec){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("project", lproject.value.id);
                fd.set("record", rec === true ? -1 : rec.id);
                if(collection.value){
                    fd.set("collection", collection.value.id);
                }
                const res = (await axios.post(await urls("notebook:sign"), fd)).data;
                if(res.reload){
                    window.location.reload();
                }
                else{
                    rec.latest = res.object;
                    if(res.signed){
                        lproject.value.signed = res.signed;
                    }
                }

            }

            async function recSign(rec){
                if(rec === true){
                    const res = (await axios.get(await urls("notebook:sign"), {
                        params: {
                            project: lproject.value.id,
                            collection: collection.value?.id,
                        }
                    })).data;
                    if(res.count > 0){
                        Dialog.create({
                            title: "Signiture confirmation",
                            message: `You are about to sign ${res.count} record(s). Do you wish to proceed?`,
                            cancel: true,
                        }).onOk(function(){
                            _recSign(rec);
                        });
                    }
                    else{
                        Notify.create({
                            message: "Nothing to sign",
                            type: "warning",
                        });
                    }
                }
                else{
                    _recSign(rec);
                }
            }

            function handleConcept(added, revision, coll=null){
                if(coll){
                    updateCollectionTree(coll);
                }
                if(revision){
                    revision.has_concept = added;
                }
                else{
                    if(collection.value){
                        collection.value.has_concept[0] = added;
                    }
                    else{
                        lhasConcept.value = added;
                    }
                }
            }

            const {
                collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, updateCollectionTree, getCollectionParents,
                addCollectionTree // treeRef, 
            } = collectionTree(collections, collectionId);

            function addCollection(){
                Dialog.create({
                    title: `Add new collection to ${collection.value ? collection.value.name : lproject.value.name}`,
                    prompt: {
                        model: "",
                        type: "text",
                        label: "Collection name",
                        isValid: val=>val.length > 2,
                    },
                    cancel: true,
                }).onOk(async function(name){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("name", name);
                    fd.set("project", lproject.value.id);
                    if(collection.value){
                        fd.set("parent", collection.value.id);
                    }
                    const res = (await axios.post(
                        await urls("notebook:add-collection"),
                        fd
                    )).data;
                    if(res.status){
                        addCollectionTree(res.object);
                        setCollection(res.object.id);
                        // window.location = res.object.url;
                    }
                });
            }

            async function getRecords(){
                const args = {project: lproject.value.id};
                if(collection.value){
                    args.collection = collection.value.id;
                }
                const res = await axios.get(await urls("notebook:get-records", [], args));
                return res.data.results;
            }

            getRecords().then(recs=>{
                records.value = recs;
            });

            async function setCollection(id){
                let coll = null;
                if(id){
                    coll = collectionMap[id];
                    if(collection.value?.id == coll.id){
                        return
                    }
                }
                else if(collection.value === null){
                    return;
                }
                collection.value = coll;
                selectedNode.value = id;
                records.value = await getRecords();
                window.history.pushState(
                    {}, null,
                    collection.value ? collection.value.url : await urls("notebook:project", [lproject.value.id])
                );
            }

            function nodeSelected(n){
                if(n){
                    setCollection(n);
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
                records.value.unshift(rec);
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
            }

            const newRecConcept = computed(function(){
                if(collection.value){
                    return collection.value.has_concept[0];
                }
                else{
                    return lhasConcept.value;
                }
            });

            return {
                records, addRecord, addCollection, recRevised, recAdded, notebookUrl, projectUrl,
                checkConcept, concept, recSign, lhasConcept, handleConcept, getChildren, setCollection, nodeSelected,
                collection, selectedNode, nodesExpanded, nodes, getCollectionParents, editorFullscreen, recFormHide,  // treeRef
                lproject, newRecConcept
            }
        },
    }
</script>
<template>
    <div>
        
        <div class="bg-sx-light-gray " style="border-bottom: solid var(--sx-light-black) 2px;">
            <div class="flex q-py-sm q-px-lg justify-between items-center">
                <div class="flex items-center fw-500 fs-1 grid-gap-05">
                    <div class="flex grid-gap-01">
                        <i class="fas fa-book q-mr-sm"></i>
                        <a :href="notebookUrl">Lab notebook</a>
                    </div>
                    <i class="text-sx-dark-green fas fa-chevron-right"></i>
                    <div>
                        <a :href="projectUrl">{{ project.name }}</a>
                    </div>

                    <template v-if="collection">
                        <i class="text-sx-dark-green fas fa-chevron-right"></i>
                        <div>
                            {{ collection.name }}
                        </div>
            <!--         </q-item-section>
                </q-item>
            </q-list>
        </div>

        <div class="grid-md-col-span-4">
            <template v-if="collection">
                <h4 class="q-my-none fs-15 fw-500">
                    <i class="far fa-copy q-mr-sm"></i>
                    {{ collection.name }}
                </h4>
                <a :href="projectUrl" class="q-my-sm fs-08 fw-500 text-italic">Project: {{project.name}}</a>
            </template>

                <h4 v-else class="q-my-none fs-15 fw-500">
                    Project: {{project.name}}
                </h4>
            
            <div class="q-mt-md text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div>
            
            <div class="grid-gap-15 q-mt-sm">
                <div class="grid-md-col-span-2">
                    <div class="q-py-xs q-px-md fs-1 bg-sx-black flex items-center grid-gap-05 grid-md-col-span-2">
                        <div class="fw-400 text-sx-white fs-12 q-pr-sm">
                            <i class="far fa-users"></i>
                        </div>
                        <q-chip class="q-ma-none fs-08" size="sm" color="white" v-for="r in project.roles">
                            <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                            {{ r.user.fullname }}
                        </q-chip>
                    </div>
                    
                    <div class="q-pt-md q-pb-sm q-px-lg fs-08 q-mt-xs text-italic fw-400 bg-sx-light-gray">
                        {{ project.description }}

                        <div class="flex items-center bg-sx-light-gray q-mt-xs">
                            <i class="fas fa-info-circle fs-15 q-mr-xs text-sx-light-black"></i>
                            <q-chip size="sm" color="sx-green" class="text-sx-white fs-07">
                                <i class="far fa-file-plus q-mr-xs"></i>
                                Created: {{ new Date(project.created).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="project.edited" size="sm" color="sx-blue" class="text-sx-white fs-07">
                                <i class="far fa-edit q-mr-xs"></i>
                                Edited
                                {{ new Date(project.edited).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="project.signed" size="sm" color="sx-black" class="text-sx-white fs-07">
                                <i class="far fa-file-signature q-mr-xs"></i>
                                Signed
                                {{ new Date(project.signed).toLocaleString() }}
                            </q-chip>
                        </div>
                    </div>



                </div>
                
                <div>
                </div>
            </div>
        <div class="full-width flex justify-between q-mt-md q-pa-sm q-pl-md bg-sx-light-gray" style="border: solid var(--sx-gray) 1px;">
            <div class="flex">
                <div class="sx-title fs-1 grid-gap-05 fw-600">
                    <i class="fas fa-bars"></i>
                    Records
                    <div class="sx-count fs-1">{{ entries.length }}</div>
                </div>
            </div>

            <div class="flex items-center grid-gap-025">
                <q-btn @click="recSign(true)" v-if="supervisor && entries.length" color="sx-blue" class="q-pl-sm fs-08 fw-600" size="sm">
                    <i class="far fa-file-signature fs-12"></i>
                    <span class="q-pl-sm fs-08">Sign all</span>
                    <q-tooltip>Sign all unsigned records record</q-tooltip>
                </q-btn>
                <q-btn @click="checkConcept()" color="primary" size="sm" class="q-pl-sm fw-600">
                    <q-badge color="red" rounded floating v-if="lhasConcept"></q-badge>
                    <i class="fas fa-plus-square fs-15 text-sx-green"></i>
                    <span class="q-pl-sm fs-08">Record</span>
                    <q-tooltip>Add record<template v-if="lhasConcept"> (has concept)</template></q-tooltip>
                </q-btn>
            </div>
            
        </div>

        <q-dialog persistent :model-value="addRecord!==false" full-width @hide="addRecord=false">

            <q-card class="bg-sx-light-gray" style="max-width: 1024px !important">
                <record-form
                    @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                    @added="recAdded" @revised="recRevised" :addRecord="addRecord"
                    class="q-pa-md" :concept="concept" @concept="handleConcept"
                    :form="form" :project="project" :collection="collection"></record-form>
            </q-card>
        </q-dialog>
        
        <q-timeline id="timeline" color="accent" class="q-mt-lg q-px-md full-width">

            <q-timeline-entry
                v-for="e in entries"
                :title="e.latest.label"
                :subtitle="new Date(e.latest.created).toLocaleString()"
                icon="far fa-text"
            >

                <record-component :record="e" @reviseRecord="checkConcept($event)">
                    <template #buttons-left>
                        <q-btn v-if="e.latest.signed_time" color="sx-blue" icon="far fa-check-circle" class="q-px-sm">
                            <q-tooltip>Signed by {{e.latest.signed_by.fullname}} on {{new Date(e.latest.signed_time).toLocaleString()}}</q-tooltip>
                        </q-btn>
                        <q-btn icon="fa fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(e)" class="q-px-sm">
                            <q-tooltip>Sign record</q-tooltip>
                        </q-btn> -->

                    </template>
                </div>
                <notebook-search :project="project" :collection="collection"></notebook-search>
            </div>
        </div>
        <div class="q-pa-md grid-gap-15 d-grid grid-md-col-5">
            <div>
                
                <div style="border: solid var(--sx-dark-gray) 2px; min-width: 350px">
                    <div class="sx-top q-pa-xs bg-sx-light-gray items-center" style="border-bottom: solid #d2d2d2 1px;">
                        <div class="sx-title fs-08 q-pl-sm grid-gap-05 fw-500">
                            <i class="far fa-copy"></i>
                            Collections
                            <div class="sx-count fs-08">{{ collections.length }}</div>
                        </div>
                        
                        <q-btn @click="addCollection" color="primary" size="sm" class="q-pl-sm fw-600">
                            <q-icon name="fas fa-plus-square q-mr-sm fs-1" color="sx-green"></q-icon>
                            <span class="fs-07">Collection</span>
                            <q-tooltip>Add collection</q-tooltip>
                        </q-btn>                
                    </div>
                    
                    <!-- <q-list class="fs-08">
                        <q-item :key="c.pk" v-for="c in collections" tag="a" :href="c.url" class="flex items-center grid-gap-05 fw-500 collection">
                            <q-item-section>
                                <div class="flex justify-between items-center">
                                    <div>
                                        <div class="flex q-mb-xs grid-gap-025 fw-600">
                                            <i class="fal fa-copy"></i>
                                            {{c.name}}
                                        </div>
                                        <div class="flex items-center grid-gap-025">
                                            <q-chip color="sx-green" class="q-ma-none text-sx-white" size="xs" style="width: fit-content">
                                                Created: {{ new Date(c.created).toDateString() }}
                                            </q-chip>
                                            <q-chip v-if="c.summary" color="sx-blue" class="q-ma-none text-sx-white" size="xs">
                                                <q-tooltip>Last edit</q-tooltip>
                                                <i class="fas fa-edit q-mr-xs"></i>
                                                {{ new Date(c.summary.edited).toDateString() }}
                                            </q-chip>
                                        </div>
                                    </div>
                                    <div class="sx-count">
                                        <q-tooltip>Number of records</q-tooltip>
                                        <i class="far fa-bars q-mr-xs"></i>
                                        {{ c.summary ? c.summary.record_count : 0}}
                                    </div>
                                </div>
                            </q-item-section>
                        </q-item>
                    </q-list> -->
                    <q-tree
                        :nodes="collectionTree" node-key="id" label-key="name" v-model:expanded="nodesExpanded"
                        @lazy-load="getChildren" v-model:selected="selected" ref="treeRef"
                    >
                        <template #default-header="{node}">
                            <div class="flex justify-between items-center full-width">
                                <div>
                                    <div class="flex q-mb-xs grid-gap-025 fw-600">
                                        <i class="fal fa-copy"></i>
                                        {{node.name}}
                                    </div>
                                    <div class="flex items-center grid-gap-025">
                                        <q-chip color="sx-green" class="q-ma-none text-sx-white" size="xs" style="width: fit-content">
                                            Created: {{ new Date(node.created).toDateString() }}
                                        </q-chip>
                                        <q-chip v-if="node.summary" color="sx-blue" class="q-ma-none text-sx-white" size="xs">
                                            <q-tooltip>Last edit</q-tooltip>
                                            <i class="fas fa-edit q-mr-xs"></i>
                                            {{ new Date(node.summary.edited).toDateString() }}
                                        </q-chip>
                                    </div>
                                </div>
                                <div class="sx-count q-ml-lg">
                                    <q-tooltip>Number of records</q-tooltip>
                                    <i class="far fa-bars q-mr-xs"></i>
                                    {{ node.summary ? node.summary.record_count : 0}}
                                </div>
                            </div>
                        </template>
                    </q-tree>
                </div>
            </div>

            <div class="grid-md-col-span-4">
                <template v-if="collection">
                    <h4 class="q-my-none fs-15 fw-500">
                        <i class="far fa-copy q-mr-sm"></i>
                        {{ collection.name }}
                    </h4>
                    <a :href="projectUrl" class="q-my-sm fs-08 fw-500 text-italic">Project: {{project.name}}</a>
                </template>

                    <h4 v-else class="q-my-none fs-15 fw-500">
                        Project: {{project.name}}
                    </h4>
                
                <!-- <div class="q-mt-md text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div> -->
                
                <div class="grid-gap-15 q-mt-sm">
                    <div class="grid-md-col-span-2">
                        <div class="q-py-xs q-px-md fs-1 bg-sx-black flex items-center grid-gap-05 grid-md-col-span-2">
                            <div class="fw-400 text-sx-white fs-12 q-pr-sm">
                                <i class="far fa-users"></i>
                            </div>
                            <q-chip class="q-ma-none fs-08" size="sm" color="white" v-for="r in project.roles">
                                <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                                {{ r.user.fullname }}
                            </q-chip>
                        </div>
                        
                        <div class="q-py-md q-px-lg fs-08 q-mt-xs text-italic fw-400 bg-sx-light-gray">
                            {{ project.description }}
                        </div>

                        <div class="flex items-center bg-sx-light-gray q-px-sm q-mt-xs">
                            <i class="fas fa-info-circle fs-15 q-mr-xs text-sx-light-black"></i>
                            <q-chip size="sm" color="sx-green" class="text-sx-white fs-07">
                                <i class="far fa-file-plus q-mr-xs"></i>
                                Created: {{ new Date(project.created).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="project.edited" size="sm" color="sx-blue" class="text-sx-white fs-07">
                                <i class="far fa-edit q-mr-xs"></i>
                                Edited
                                {{ new Date(project.edited).toLocaleString() }}
                            </q-chip>
                            
                            <q-chip v-if="project.signed" size="sm" color="sx-black" class="text-sx-white fs-07">
                                <i class="far fa-file-signature q-mr-xs"></i>
                                Signed
                                {{ new Date(project.signed).toLocaleString() }}
                            </q-chip>
                        </div>


                    </div>
                    
                    <div>
                    </div>
                </div>
                <div class="full-width flex justify-between q-mt-lg q-pa-sm q-pl-md bg-sx-light-gray" style="border: solid var(--sx-gray) 1px;">
                    <div class="flex">
                        <div class="sx-title fs-1 grid-gap-05 fw-600">
                            <i class="fas fa-bars"></i>
                            Records
                            <div class="sx-count fs-1">{{ entries.length }}</div>
                        </div>
                    </div>

                    <div class="flex items-center grid-gap-025">
                        <q-btn @click="recSign(true)" v-if="supervisor && entries.length" color="sx-blue" class="q-pl-sm fs-08 fw-600" size="sm">
                            <i class="far fa-file-signature fs-12"></i>
                            <span class="q-pl-sm fs-08">Sign all</span>
                            <q-tooltip>Sign all unsigned records record</q-tooltip>
                        </q-btn>
                        <q-btn @click="checkConcept()" color="primary" size="sm" class="q-pl-sm fw-600">
                            <q-badge color="red" rounded floating v-if="lhasConcept"></q-badge>
                            <i class="fas fa-plus-square fs-15 text-sx-green"></i>
                            <span class="q-pl-sm fs-08">Record</span>
                            <q-tooltip>Add record<template v-if="lhasConcept"> (has concept)</template></q-tooltip>
                        </q-btn>
                    </div>
                    
                </div>

                <q-dialog persistent :model-value="addRecord!==false" full-width @hide="addRecord=false">

                    <q-card class="bg-sx-light-gray" style="max-width: 1024px !important">
                        <record-form
                            @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                            @added="recAdded" @revised="recRevised" :addRecord="addRecord"
                            class="q-pa-md" :concept="concept" @concept="handleConcept"
                            :form="form" :project="project" :collection="collection"></record-form>
                    </q-card>
                </q-dialog>
            
                <q-timeline id="timeline" color="accent" class="q-mt-lg q-px-md full-width">

                    <q-timeline-entry
                        v-for="e in entries"
                        :title="e.latest.label"
                        :subtitle="new Date(e.latest.created).toLocaleString()"
                        icon="far fa-text"
                    >

                        <record-component :record="e" @reviseRecord="checkConcept($event)">
                            <template #buttons-left>
                                <q-btn v-if="e.latest.signed_time" color="sx-blue" icon="far fa-check-circle" class="q-px-sm">
                                    <q-tooltip>Signed by {{e.latest.signed_by.fullname}} on {{new Date(e.latest.signed_time).toLocaleString()}}</q-tooltip>
                                </q-btn>
                                <q-btn icon="fa fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(e)" class="q-px-sm">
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
    import {hasKey, keySort, urls, DefaultDict} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordForm from "./RecordForm";
    import RecordComponent from "./RecordComponent";
    import NotebookSearch from "./NotebookSearch";

    export default {
        components: {
            RecordForm, RecordComponent, DialogHeader, NotebookSearch
        },
        props: [
            "project", "collectionId", "collections",
            "form", "supervisor", "hasConcept", "collectionNodes"
        ],
        setup(props){
            const {project, collectionId, hasConcept, collectionNodes} = toRefs(props);
            const lhasConcept = ref(hasConcept.value);

            const projectUrl = ref("");
            urls("notebook:project", [project.value.pk]).then(purl=>{
                    projectUrl.value = purl;
            });

            const notebookUrl = ref("");
            urls("notebook:notebook").then((nurl)=>{
                    notebookUrl.value = nurl;
            });
            
            function addCollection(){
                Dialog.create({
                    title: "Add new collection",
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
                    fd.set("project", project.value.pk);
                    if(collection.value){
                        fd.set("parent", collection.value.id);
                    }
                    const res = (await axios.post(
                        await urls("notebook:add-collection"),
                        fd
                    )).data;
                    if(res.status){
                        window.location = res.object.url;
                    }
                });
            }

            // const entries = ref([...initRecords.value]);
            const entries = ref([]);
            const addRecord = ref(false);

            function recRevised(rec){
                for(let i=0; i < entries.value.length; i++){
                    const e = entries.value[i];
                    if(e.pk == rec.pk){
                        entries.value[i] = rec;
                        break;
                    }
                }
                addRecord.value = false;
                Notify.create({
                    message: "New revision of record added",
                    type: "positive",
                });
            }

            function recAdded(rec){
                entries.value.unshift(rec);
                addRecord.value = false;
                lhasConcept.value = false;
                Notify.create({
                    message: "New record added",
                    type: "positive",
                });
            }

            const concept = ref(null);

            async function checkConcept(rec=null){
                const params = {};
                if(rec){
                    params["record"] = rec.pk;
                }
                else{
                    params.project = project.value.pk;
                    params.collection = collection.value?.pk;
                }
                const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
                concept.value = res.result;
                addRecord.value = rec || true;
            }

            async function _recSign(rec){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("project", project.value.pk);
                fd.set("record", rec === true ? -1 : rec.pk);
                if(collection.value){
                    fd.set("collection", collection.value.pk);
                }
                const res = (await axios.post(await urls("notebook:sign"), fd)).data;
                if(res.reload){
                    window.location.reload();
                }
                else{
                    rec.latest = res.object;
                }

            }

            async function recSign(rec){
                if(rec === true){
                    const res = (await axios.get(await urls("notebook:sign"), {
                        params: {
                            project: project.value.pk,
                            collection: collection.value?.pk,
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

            function handleConcept(added, revision){
                if(revision){
                    revision.has_concept = added;
                }
                else{
                    lhasConcept.value = added;
                }
            }
            

            
            const tree = [];
            const collectionMap = {};
            const coll2children = new DefaultDict(Array);
            const nodesExpanded = ref([]);
            for(const c of collectionNodes.value){
                collectionMap[c.id] = c;
                if(c.is_root_node){
                    tree.push(c);
                }
                if(c.parent_id){
                    coll2children[c.parent_id].push(c.id);
                }

            }

            function addChildren(n){
                if(hasKey(coll2children, n.id)){
                    nodesExpanded.value.push(n.id);
                    n.children = [];
                    for(const child_id of coll2children[n.id]){
                        const child = collectionMap[child_id];
                        addChildren(child);
                        n.children.push(child);
                    }
                }
                else if(!n.is_leaf_node){
                    n.lazy = true;
                }
            }

            for(const r of tree){
                addChildren(r);
            }

            const collectionTree = ref(tree);

            async function getChildren({done, key}){
                const res = (await axios.get(await urls("notebook:get-child-collections", [key]))).data;
                for(const c of res.collections){
                    collectionMap[c.id] = c;
                }
                return done(res.collections);
            }


            const collection = ref(null);
            if(collectionId.value){
                collection.value = collectionMap[collectionId.value];
            }

            async function getRecords(){
                const args = {project: project.value.id};
                if(collection.value){
                    args.collection = collection.value.id;
                }
                const res = await axios.get(await urls("notebook:get-records", [], args));
                return res.data.results;
            }

            getRecords().then(recs=>{
                entries.value = recs;
            });
            const selected = ref(null);
            const treeRef = ref(null);
            watch(selected, async function(){
                collection.value = selected.value ? treeRef.value.getNodeByKey(selected.value) : null;
                entries.value = await getRecords();
                window.history.pushState({}, null, collection.value ? collection.value.url : await urls("notebook:project", [project.value.id]));
            });

            return {
                entries, addRecord, addCollection, recRevised, recAdded, notebookUrl, projectUrl,
                checkConcept, concept, recSign, lhasConcept, handleConcept, collectionTree, getChildren,
                collection, selected, treeRef, nodesExpanded
            }
        },
    }
</script>
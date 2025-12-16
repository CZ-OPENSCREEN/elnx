<template>
    <div class="relative-position q-px-md notebook-entry-right q-py-md q-mb-md">
        <div class="notebook-entry-header fs-07 fw-600 text-sx-light-black flex grid-gap-05 items-center justify-between no-wrap q-px-sm q-pb-sm"
            style="border-bottom: dashed #d2d2d2 1px"
        >
            <div class="flex items-center grid-gap-05">
                <span :draggable="recMove"
                    @dragstart="dragStart($event, rec)" @dragMove="dragOver" :class="{'cursor-grab': recMove}" @dragend="$emit('dragend')">
                    
                    <q-btn size="xs" flat dense icon="fa fa-link" class="q-mr-xs notebook-link" v-if="project">
                        <q-menu>
                            <q-list>
                                <q-item v-close-popup clickable @click="getLink()">
                                    <q-item-section>
                                        Link to this record
                                    </q-item-section>
                                </q-item>
                                <q-item v-close-popup clickable @click="getLink(rec.latest.pk)">
                                    <q-item-section>
                                        Link to this record version
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                    </q-btn>


                    <i class="far fa-calendar-alt q-mr-xs"></i>
                    {{new Date(rec.latest.created).toLocaleString()}}
                    <span class="text-sx-black">by {{rec.latest.user.fullname}}</span>
                    
                </span>
                
                <span v-if="rec.imported">
                    <q-icon name="fa fa-download" class="fa-rotate-180"></q-icon>
                    <q-tooltip>This record was imported on {{new Date(rec.imported).toLocaleString()}}</q-tooltip>
                </span>

                <template v-if="collectionMap">
                    <q-chip v-if="collectionMap[rec.collection]?.is_root_node || false" size="sm" color="sx-dark-gray" class="text-sx-white items-center lh-1 q-ma-none">
                        <i class="far fa-copy q-mr-xs"></i>
                        unassigned
                        <q-tooltip>No collection assigned</q-tooltip>
                    </q-chip>

                    <a v-else :href="collectionMap[rec.collection]?.url" @click.prevent="$emit('update:collection', rec.collection)">
                        <q-chip size="sm" :color="collection !== null && collection.id == rec.collection ? 'sx-dark-green' : 'primary'" class="text-sx-white items-center lh-1 q-ma-none">
                            <i class="far fa-copy q-mr-xs"></i>
                            {{collectionMap[rec.collection]?.name}}
                        </q-chip>
                        <q-tooltip>Collection</q-tooltip>
                    </a>
                </template>


                <template v-if="rec.deleted">
                    <q-chip size="sm" color="sx-red" class="text-sx-white items-center lh-1 q-ma-none">
                        <i class="fas fa-power-off q-mr-xs"></i>
                        {{new Date(rec.deleted).toLocaleString()}}
                        <q-tooltip>Hidden</q-tooltip>
                    </q-chip>
                </template>
            </div>
            


            <div class="entry-buttons flex items-center grid-gap-025 no-wrap">
                <q-btn icon="fa fa-comments" color="primary" dense flat @click="commentsDialog=true">
                    <q-badge floating :color="rec.comments == 0 ? 'primary' : 'info'">{{rec.comments}}</q-badge>
                    <q-tooltip>Comments</q-tooltip>
                </q-btn>
                <q-btn dense flat v-if="rec.latest.signed_time" color="sx-blue" icon="fas fa-check-circle" class="q-px-xs">
                    <q-tooltip>Signed by {{rec.latest.signed_by.fullname}} on {{new Date(rec.latest.signed_time).toLocaleString()}}</q-tooltip>
                </q-btn>
                <template v-if="!viewOnly">
                    <q-btn
                        flat dense icon="far fa-file-signature" color="sx-blue" @click="$emit('sign', rec)" class="q-px-sm"
                        v-if="!rec.latest.signed_time && supervisor"
                    >
                        <q-tooltip>Sign record</q-tooltip>
                    </q-btn>


                    <q-btn dense flat color="sx-black" icon="far fa-history" v-if="rec.versions > 1" class="relative-position">
                        <q-badge rounded floating class="fs-08 fw-600" color="sx-dark-black">
                            {{rec.versions}}
                        </q-badge>
                        <q-tooltip>Show history</q-tooltip>
                        <q-menu @show="getVersions">
                            <q-list separator style="width: fit-content;">
                                <q-item>
                                    <q-item-section class="fs-08 fw-600">Previous record versions</q-item-section>
                                </q-item>
                                <q-item v-for="(v, index) in versions" clickable @click="oldVersionId=v.id" class="flex grid-gap-1">
                                    <q-item-section><span class="sx-badge" style="width: fit-content;">{{index + 1}}</span></q-item-section>
                                    <q-item-section side>
                                        <q-item-label class="fs-07">
                                            <div>
                                                {{new Date(v.created).toLocaleString()}}
                                            </div>
                                            <div v-if="v.imported">
                                                {{new Date(v.imported).toLocaleString()}}
                                                <q-icon name="fa fa-download" class="fa-rotate-180"></q-icon>
                                                <q-tooltip>Date imported</q-tooltip>
                                            </div>
                                        </q-item-label>
                                        <q-item-label caption class="fw-600 text-sx-black">
                                            <span v-if="v.signed">
                                                <q-icon name="fa fa-check-circle" color="info"></q-icon>
                                                <q-tooltip>Signed by {{v.signed_by}} on {{new Date(v.signed).toLocaleString()}}</q-tooltip>
                                            </span>
                                            {{v.user}}
                                        </q-item-label>
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                    </q-btn>

                    <q-btn v-if="rec.latest.metadata && project" icon="far fa-clipboard-list" dense flat color="primary">
                        <q-tooltip>View metadata</q-tooltip>
                        <q-menu :model-value="viewMetadata" @update:model-value="viewMetadata = $event" persistent anchor="bottom left" self="top left">
                            <q-card style="min-width: 500px;">
                                <q-card-section class="q-pa-md">
                                    <component :is="metaComponent" no-header no-edit :model-value="rec.latest.metadata" />
                                    <!--<metadata-block :metadata="rec.latest.metadata" :show-title="false" />-->
                                </q-card-section>
                            </q-card>
                        </q-menu>
                    </q-btn>

                    <q-btn dense flat color="warning" icon="far fa-edit" @click="$emit('reviseRecord', rec)" v-if="contributor">
                        <q-badge color="red" floating rounded v-if="rec.has_concept"></q-badge>
                        <q-tooltip>Edit record <template v-if="rec.has_concept">(has concept)</template></q-tooltip>
                    </q-btn>

                    <q-btn v-if="zenodoExport && author && project" dense flat color="primary" @click="startZenodoUpload">
                        <img src="../assets/img/zenodo_logo.svg" style="height: 22px; width: auto;" />
                        <q-tooltip>Publish to Zenodo</q-tooltip>
                    </q-btn>

                    <zenodo-export v-if="showZenodoDialog" :rec="rec" @close="closeZenodoDialog" />

                    <q-btn dense flat :color="!rec.deleted ? 'negative' : 'sx-dark-green'" :icon="`fas ${rec.deleted ? 'fa-power-off' : 'fa-power-off'}`" @click="delRec" v-if="author && project">
                        <q-tooltip>{{rec.deleted ? 'Restore' : 'Hide'}} record</q-tooltip>
                    </q-btn>
                </template>
            </div>
        </div>
        
        <div class="fw-600 fs-12 q-pt-sm q-mt-sm flex justify-between q-px-sm"
            :draggable="recMove" @dragstart="dragStart($event, rec)" @dragMove="dragOver"
            :class="{'cursor-grab': recMove}"
        >
            <span v-if="recMove || !latestLink">{{ rec.latest.label }}</span>
            <a v-else :href="latestLink" @click.prevent="$emit('recordDetail', rec)">{{ rec.latest.label }}</a>
            
            <div v-if="rec.latest.tags.length" class="flex grid-gap-01">
                <q-chip
                    v-for="tag in rec.latest.tags" :key="tag" :color="tagFilters && tagFilters.has(tag) ? 'accent' : 'primary'" clickable text-color="white"
                    dense class="q-ma-none q-pa-sm fs-07" size="sm" @click="$.emit('toggleTag', tag)"
                >
                    <i class="fas fa-tag q-mr-xs fs-07"></i>
                    {{ tag }}
                </q-chip>
                <!-- <span class="tag" v-for="tag in rec.latest.tags">{{tag}}</span> -->
            </div>
        </div>
    
        <record-inner :no-gallery="viewOnly" :record="rec" ref="recordRefs" @reviseRecord="(evt) => contributor ? $emit('reviseRecord', rec, evt) : false" v-if="!hideBody || showBody.includes(rec.id)" />
        
        <q-dialog :model-value="oldVersionId !== null" @hide="hideOldVersions" full-height full-width>
            <q-card>
                <dialog-header>
                    <template v-if="oldVersion !== null">
                        Record version from {{(new Date(oldVersion.created)).toLocaleString()}}
                    </template>
                    
                    <template #right>
                        <div class="flex grid-gap-025 items-center q-mr-sm">
                            <!-- <q-toggle v-model="showDiff" label="Show diff" left-label>
                                <q-tooltip>Show differences with the selected version of the record</q-tooltip>
                            </q-toggle> -->

                            <q-btn dense class="q-pa-none q-pl-sm" color="sx-light-black">
                                <q-toggle size="xs" left-label label="Show diff" v-model="showDiff" color="sx-green" class="fw-600 fs-08">
                                    <q-tooltip>Show differences with the selected version of the record</q-tooltip>
                                </q-toggle>
                            </q-btn>
                            
                            <q-btn-toggle
                                style="height: fit-content; font-size: 0.7rem"
                                padding="0.25rem 0.5rem"
                                v-model="diffMode"
                                toggle-color="sx-dark-green"
                                unelevated
                                dense
                                color="secondary"
                                :disable="!showDiff"
                                :options="[
                                  {label: 'Prev', value: 'prev'},
                                  {label: 'Last', value: 'latest'},
                                ]"
                            />
                        </div>
                    </template>
                </dialog-header>
                <q-card-section style="height: calc(100% - 50px);">
                    <q-carousel
                        v-model="oldVersionId" ref="carousel"
                        transition-prev="slide-right"
                        transition-next="slide-left"
                        animated
                        swipeable
                        navigation
                        padding
                        arrows
                        height="100%"
                        control-color="primary"
                        class="rounded-borders"
                    >
                        <q-carousel-slide v-for="ver in versions" :key="ver.pk" :name="ver.id">
                            <q-inner-loading :showing="oldVersion === null"></q-inner-loading>
                            <record-wrapper
                                v-if="oldVersion !== null" view-only :rec="{...rec, latest: oldVersion}" :project="project"
                                :collection-map="collectionMap" :collection="collection" id="rec-history" class="q-pb-xl"
                            />
                        </q-carousel-slide>
                    </q-carousel>
                </q-card-section>
            </q-card>
        </q-dialog>

        <q-dialog v-model="commentsDialog" :persistent="commentsPersistent" @hide="commentsHide()" full-width position="bottom">
            <q-card>
                <dialog-header>Comments for record {{rec.latest.label}}</dialog-header>
                <q-card-section>
                    <record-comments @persistent="commentsPersistent=$event" @refresh="commentsRefresh=true" :record="rec" />
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>

</template>

<style scoped>
    @media print {
        #notebook-entries{
            margin-top: 0rem !important;
        }

        #notebook-entries .notebook-entry-right{
            width: 98vw !important;
            min-width: 98vw !important;
            max-width: 98vw !important;
            margin-left: -0.5rem !important;
            margin-bottom: 1rem !important;
            border: none !important;
            box-shadow: none !important;
            padding-top: 0rem !important;
        }

        .entry-buttons, .notebook-link, .notebook-entry-files{
            display: none;
        }
    }

    .cursor-grab{
        cursor: grab;
    }

    #notebook-entries .notebook-entry-right{
        border-top: solid var(--sx-gray) 5px;
        box-shadow: rgba(0, 0, 0, 0.05) 0px 6px 24px 0px, rgba(0, 0, 0, 0.08) 0px 0px 0px 1px;
        max-width: calc(100vw - 72px);
        overflow-x: auto;
    }

    @media (min-width: 768px){

        #notebook-entries .notebook-entry-right{
            max-width: calc(100vw - 446px);
            overflow-x: auto;
        }
    }

    .entry-buttons{
        opacity: 0.7;
    }

    .entry-buttons:hover{
        opacity: 1;
    }

</style>

<style>
    #rec-history ins, #rec-history ins *{
        text-decoration: none !important;
        background-color: var(--sx-light-green) !important;
    }

    #rec-history del, #rec-history del *{
        text-decoration: none !important;
        background-color: var(--sx-light-red) !important;
    }
</style>

<script>
    import {ref, toRefs, watch, computed, inject, defineAsyncComponent} from "vue";
    import { Notify, Dialog } from 'quasar'
    import axios from "axios";

    import {urls, copyToClipboard, safeHtml} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordInner from "./RecordInner";
    import RecordComments from "./RecordComments";
    import ZenodoExport from "./ZenodoExport.vue";
    import MetadataBlock from "@screenx/sxmetadata/components/MetadataBlock";

    export default {
        name: "RecordWrapper",
        props: {
            project: Object,
            rec: Object,
            // checkConcept: Function,
            recMove: Boolean,
            hideBody: Boolean,
            showBody: Array,
            collection: Object,
            collectionMap: Object,
            supervisor: Boolean,
            contributor: Boolean,
            viewOnly: {
                type: Boolean,
                default: false,
            },
            tagFilters: Set,
            zenodoExport: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["update:collection", "reviseRecord", "sign", "deleteRecord", "dragend", "toggleTag", "refresh", "recordDetail"],
        components: {RecordInner, DialogHeader, RecordComments, ZenodoExport, MetadataBlock},
        setup(props, {emit}){
            const {rec, project} = toRefs(props);

            const versions = ref([]);
            const oldVersions = ref({});
            const oldVersionId = ref(null);
            const latestLink = ref("");
            const showDiff = ref(false);
            const diffMode = ref("prev");

            const viewMetadata = ref(false);
            const metaComponent = defineAsyncComponent(function(){
                return import("./RecordMetadata")
            });
            
            if(project.value){
                urls("notebook:record", [],
                    {
                        project: project.value.id,
                        recid: "0000",
                        version: "latest",
                    }
                ).then((lurl)=>{
                    latestLink.value = lurl.replace("0000", rec.value.id);
                });
            }

            function dragStart(evt, rec){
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

            async function getVersions(){
                const res = (await axios.get(
                    await urls("notebook:record-versions", [rec.value.pk]),
                )).data.results;

                const lr = rec.value.latest;
                res.push({
                    id: lr.id,
                    created: lr.created,
                    user: lr.user.fullname,
                    latest: true,
                });
                versions.value = res;
            }

            async function getVersion(id, diffMode=null){
                try{
                    return (await axios.get(
                        await urls("notebook:get-version", [id]),
                        {
                            params: {
                                diff: diffMode
                            },
                            timeout: diffMode ? 10000 : 0,
                        }
                    )).data.object;
                }
                catch(e){
                    console.log(e);
                    if(e.code == "ECONNABORTED"){
                        Notify.create({
                            message: "Diff computing took too long (that may happen if the diff is too complex)",
                            type: "negative",
                        });
                    }
                    if(!oldVersions.value[id]){
                        oldVersions.value[id] = await getVersion(id);
                    }
                    return {
                        ...oldVersions.value[id],
                        text: "",
                    }
                }
            }

            const oldVersionKey = computed(function(){
                return `${oldVersionId.value}${showDiff.value ? `_${diffMode.value}` : ''}`;
            });

            watch([oldVersionId, showDiff, diffMode], async function([id, sd, dm], [oldId, oldSd, oldDm]){
                if(!oldId){
                    window.addEventListener("keydown", keybordSlideControl);
                }
                if(id){
                    // const ovKey = `${id}${sd ? `_${dm}` : ''}`;
                    if(!oldVersions.value[oldVersionKey.value]){
                        oldVersions.value[oldVersionKey.value] = await getVersion(id, sd ? dm : null);
                    }
                }
            });

            const carousel = ref(null);

            function keybordSlideControl(evt){
                switch(evt.key){
                    case "ArrowLeft":
                        carousel.value.previous();
                        break;
                    case "ArrowRight":
                        carousel.value.next();
                        break;

                }
            }

            const oldVersion = computed(function(){
                return oldVersions.value[oldVersionKey.value] || null;
            });

            async function getLink(version=null){
                let ord;
                if(version !== null){
                    ord = (await axios.get(
                        await urls(
                            "notebook:get-version-ord", [version]
                        )
                    )).data.ord;
                }
                const url = await urls("notebook:record", [],
                    {
                        project: project.value.id,
                        recid: rec.value.id,
                        version: version === null ? "latest" : `v${ord}`,
                    }
                );
                const loc = window.location;
                const href = `${loc.protocol}//${loc.host}${url}`;
                copyToClipboard(href, {"text/html": safeHtml`<a href='${href}'>${rec.value.latest.label}</a>`});
                Notify.create({
                    message: "Record link copied to clipboard",
                    type: "positive",
                });
            }

            function hideOldVersions(){
                oldVersionId.value = null;
                oldVersions.value = {};
                window.removeEventListener("keydown", keybordSlideControl);
            }

            const user = inject("user");
            const author = computed(function(){
                return rec.value.user == user.pk;
            });

            function delRec(){
                Dialog.create({
                    message: `Are you sure you want to ${rec.value.deleted ? 'restore' : 'hide'} this record?`,
                    cancel: true,
                }).onOk(function(){
                    emit('deleteRecord', rec.value)
                });
            }

            async function showVersion(id){
                if(versions.value.length == 0){
                    await getVersions();
                }
                oldVersionId.value = id;

            }

            const commentsRefresh = ref(false);
            function commentsHide(){
                if(commentsRefresh.value){
                    emit("refresh");
                }
            }

            const commentsPersistent = ref(false);

            const showZenodoDialog = ref(false);

            const startZenodoUpload = () => {
                showZenodoDialog.value = true;
            }

            const closeZenodoDialog = () => {
                showZenodoDialog.value = false;
            }
            
            return {
                versions, oldVersionId, getVersion, getVersions, dragStart, dragOver,
                getLink, latestLink, oldVersion, hideOldVersions, carousel, author, delRec, showVersion,
                showDiff, diffMode, commentsDialog: ref(false), commentsRefresh, commentsHide, commentsPersistent, 
                showZenodoDialog, startZenodoUpload, closeZenodoDialog, viewMetadata, metaComponent,
            }
        }
    }
</script>

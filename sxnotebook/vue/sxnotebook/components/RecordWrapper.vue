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

                    <q-btn dense flat color="warning" icon="far fa-edit" @click="$emit('reviseRecord', rec)" v-if="contributor">
                        <q-badge color="red" floating rounded v-if="rec.has_concept"></q-badge>
                        <q-tooltip>Edit record <template v-if="rec.has_concept">(has concept)</template></q-tooltip>
                    </q-btn>

                    <q-btn v-if="author && project" dense flat color="primary" icon="fas fa-globe" @click="startZenodoUpload">
                        <q-tooltip>Publish to Zenodo</q-tooltip>
                    </q-btn>

                    <q-btn v-if="author && project" dense flat color="primary" @click="startZenodoUpload">
                        <img src="https://about.zenodo.org/static/img/icons/zenodo-icon-blue.svg" style="height: 22px; width: auto;" />
                        <q-tooltip>Publish to Zenodo</q-tooltip>
                    </q-btn>

                    <q-dialog v-model="showZenodoDialog" persistent>
                        <q-card style="min-width: 500px; max-width: 90vw">
                            <q-card-section>
                                <div class="text-h6">Publish to <a href="https://zenodo.org/" target="_blank" class="text-primary">Zenodo</a></div>
                                <div class="text-subtitle2 q-mt-sm">Review metadata before publishing:</div>
                                <q-btn dense flat icon="fa fa-times" class="absolute-top-right q-mr-sm q-mt-sm" v-close-popup />
                            </q-card-section>

                            <q-card-section>
                                <q-input v-model="zenodoMetadata.title" label="Title" dense filled class="required-field"/>
                                <q-input v-model="zenodoMetadata.description" type="textarea" label="Description" dense filled class="q-mt-sm required-field" />
                                <q-select v-model="zenodoMetadata.upload_type" :options="uploadTypeOptions" label="Upload Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                                <q-select v-if="zenodoMetadata.upload_type ==='publication'" v-model="zenodoMetadata.extra_metadata.publication_type" :options="publicationTypeOptions" label="Publication Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                                <q-select v-if="zenodoMetadata.upload_type ==='image'" v-model="zenodoMetadata.extra_metadata.image_type" :options="imageTypeOptions" label="Image Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                                <q-select v-model="zenodoMetadata.access_right" :options="accessRightOptions" label="Access Right" dense filled emit-value map-options class="q-mt-sm required-field" />
                                <q-select ref="licenseSelectRef" v-if="zenodoMetadata.access_right ==='open' || zenodoMetadata.access_right === 'embargoed'" v-model="zenodoMetadata.extra_metadata.license" :options="licenseOptions" label="License" dense filled emit-value map-options class="q-mt-sm" @focus="onLicenseSelect" :loading="fetchingLicenses" />
                                <q-input v-if="zenodoMetadata.access_right === 'embargoed'" v-model="zenodoMetadata.extra_metadata.embargo_date" type="date" label="Embargo Date" dense filled class="q-mt-sm required-field" :min="(new Date()).toISOString().split('T')[0]" />
                                <!-- Access conditions are probably no longer supported, although they are listed in the current Zenodo documentation (https://developers.zenodo.org/#representation) -->
                                <!--<q-input v-if="zenodoMetadata.access_right === 'restricted'" v-model="zenodoMetadata.extra_metadata.access_conditions" type="textarea" label="Access Conditons" dense filled class="q-mt-sm" />-->
                                <q-btn size="sm" flat dense color="primary" :label="showAdvancedMetadata ? 'Less' : 'More'" :icon="showAdvancedMetadata ? 'fa fa-caret-up' : 'fa fa-caret-down'" @click="onExtraMetadata" class="q-mt-sm" />
                                <div v-show="showAdvancedMetadata" class="q-mt-md">    
                                    <q-input v-for="field in extraMetadataFields"
                                        :key="field.value"
                                        v-model="zenodoMetadata.extra_metadata[field.value]"
                                        :label="field.label"
                                        dense
                                        filled
                                        class="q-mt-sm"
                                    >
                                        <q-tooltip v-if="field.value === 'doi'">
                                            If DOI provided, it must be valid (e.g., 10.5281/zenodo.1234567)<br>
                                            If left empty, Zenodo will assign a DOI           
                                        </q-tooltip>
                                    </q-input>
                                </div>
                                <q-separator spaced />
                                <div class="text-subtitle1 q-mt-md">Creators</div>
                                <div class="row q-col-gutter-sm q-mb-md">
                                    <q-chip v-for="(creator, index) in zenodoMetadata.creators" 
                                        :key="index"
                                        outline
                                        clickable
                                        :color="selectedCreatorIndex === index ? 'primary' : 'grey-5'"
                                        text-color="black"
                                        @click="toggleSlectedCreator(index)"
                                        removable
                                        removable-icon="close"
                                        @remove="removeCreator(index)"
                                    >
                                        {{ creator.name }}
                                    </q-chip>
                                    <q-btn dense flat round color="secondary" icon='fa fa-plus' @click="addCreator" />
                                </div>
                                <div v-if="selectedCreatorIndex !== null" class="q-pa-sm bg-grey-2 rounded-borders">
                                    <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].name" label="Name (Last Name, First Name)" dense filled class="required-field" />
                                    <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].affiliation" label="Affiliation" dense filled class="q-mt-sm" />
                                    <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].orcid" label="ORCID" dense filled class="q-mt-sm">
                                        <q-tooltip>
                                            If ORCID provided, it must be valid (e.g., 0000-0002-1825-0097)
                                        </q-tooltip>
                                    </q-input>
                                    <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].gnd" label="GND" dense filled class="q-mt-sm">
                                        <q-tooltip>
                                            If GND provided, it must be valid (e.g., 4079154-3)
                                        </q-tooltip>
                                    </q-input>
                                </div>
                            </q-card-section>

                            <q-inner-loading :showing="isPublishing">
                            <q-spinner size="50px" color="primary" />
                            </q-inner-loading>

                            <q-card-actions align="right">
                            <q-btn flat label="Cancel" color="primary" v-close-popup />
                            <q-btn flat label="Draft" color="primary" @click="() => publishToZenodo(true)"/>
                            <q-btn flat label="Publish" color="primary" :disable="!hasFiles" @click="showPublishConfirm=true"/>
                            </q-card-actions>
                        </q-card>
                    </q-dialog>

                    <q-dialog v-model="showPublishConfirm" persistent>
                        <q-card>
                            <q-card-section class="q-pt-none">
                            <div class="text-h6">Are you sure?</div>
                            <div class="text-subtitle2 q-mt-sm">Published records cannot be deleted from Zenodo.</div>
                            </q-card-section>

                            <q-card-actions align="right">
                            <q-btn flat label="Cancel" color="primary" v-close-popup />
                            <q-btn flat label="Publish" color="primary" @click="confirmPublish" />
                            </q-card-actions>
                        </q-card>
                    </q-dialog>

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

    .required-field >>> .q-field__label::after {
        content: ' *';
        color: red;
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
    import {ref, toRefs, watch, computed, inject, reactive, nextTick} from "vue";
    import { Notify, Dialog, Cookies } from 'quasar'
    import axios from "axios";

    import {urls, copyToClipboard, safeHtml} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordInner from "./RecordInner";
    import RecordComments from "./RecordComments";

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
        },
        emits: ["update:collection", "reviseRecord", "sign", "deleteRecord", "dragend", "toggleTag", "refresh", "recordDetail"],
        components: {RecordInner, DialogHeader, RecordComments},
        setup(props, {emit}){
            const {rec, project} = toRefs(props);

            const versions = ref([]);
            const oldVersions = ref({});
            const oldVersionId = ref(null);
            const latestLink = ref("");
            const showDiff = ref(false);
            const diffMode = ref("prev");
            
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
            
            const uploadTypeOptions = ref([]);
            const accessRightOptions = ref([]);
            const publicationTypeOptions = ref([]);
            const imageTypeOptions = ref([]);
            const showAdvancedMetadata = ref(false);

            const selectedCreatorIndex = ref(null);

            const showZenodoDialog = ref(false);

            const hasFiles = computed(() => rec.value.latest.files && rec.value.latest.files.length > 0);
            
            async function startZenodoUpload() {
                selectedCreatorIndex.value = null;
                const response = await axios.post(
                    await urls('notebook:start-zenodo-upload', [rec.value.latest.id]), {}, {
                        headers: {
                            "X-CSRFToken": Cookies.get("csrftoken"),
                        }
                });

                Object.assign(zenodoMetadata, response.data.upload);

                await fetchZenodoChoices('upload_type', uploadTypeOptions );
                await fetchZenodoChoices('access_right', accessRightOptions );
                await fetchZenodoChoices('publication_type', publicationTypeOptions );
                await fetchZenodoChoices('image_type', imageTypeOptions );

                showZenodoDialog.value = true;
            }

            async function fetchZenodoChoices(fieldName, choices) {
                const response = await axios.get(`/notebook/zenodo-choices/${fieldName}`);
                choices.value = response.data[fieldName];
            }

            const licenseOptions = ref([]);
            const fetchingLicenses = ref(false);
            const licenseSelectRef = ref(null);

            // fetching licenses only when requested, because they load slow
            async function onLicenseSelect() {
                if (licenseOptions.value.length === 0) {
                    fetchingLicenses.value = true;
                    await fetchZenodoLicenses(licenseOptions);
                    fetchingLicenses.value = false;

                    nextTick(() => {
                        licenseSelectRef.value.showPopup();
                    })
                }
            }

            // parallel approch to make the fetching faster
            async function fetchZenodoLicenses(choices) {
                const licensesUrl = 'https://zenodo.org/api/vocabularies/licenses';
                try {
                    const size = 100; // max per page
                    // get first page to find total licenses count
                    const firstResponse = await axios.get(licensesUrl, {params: { page: 1, size, sort: 'title' }});
                    const total = firstResponse.data.hits.total;
                    const totalPages = Math.ceil(total / size);
                    const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

                    // requests in parallel
                    const requests = pages.map(page =>
                    axios.get(licensesUrl, {
                        params: { page, size, sort: 'title' }
                    }));

                    const responses = await Promise.all(requests);
                    const allLicenses = responses.flatMap(res => res.data.hits.hits);

                    choices.value = allLicenses.map(lic => ({
                    label: lic.title?.en || lic.id,
                    value: lic.id
                    }));
                } catch (error) {
                    console.error("Failed to load licenses:", error);
                    choices.value = [];
                }
            }

            function toggleSlectedCreator(index) {
                if (selectedCreatorIndex === null || selectedCreatorIndex.value !== index) {
                    selectedCreatorIndex.value = index;
                } else {
                    selectedCreatorIndex.value = null;
                }
            }

            function addCreator() {
                zenodoMetadata.creators.push({ name: '', affiliation: '', orcid: '', gnd: '' });
                selectedCreatorIndex.value = zenodoMetadata.creators.length - 1;
            }

            function removeCreator(index) {
                zenodoMetadata.creators.splice(index, 1);
                if (selectedCreatorIndex.value === index) {
                    selectedCreatorIndex.value = null;
                } else if (selectedCreatorIndex.value > index) {
                    selectedCreatorIndex.value--;
                }
            }

            const extraMetadataFields = ref([]);

            async function onExtraMetadata() {
                showAdvancedMetadata.value = !showAdvancedMetadata.value;
                const response = await axios.get('/notebook/zenodo-extra-metadata');
                extraMetadataFields.value = response.data.fields;
            }

            const showPublishConfirm = ref(false);

            function confirmPublish() {
                showPublishConfirm.value = false;
                publishToZenodo(false);
            }

            // "reactive" can dynamically add properties
            const zenodoMetadata = reactive({
                id: null,
                title: '',
                description: '',
                upload_type: '',
                access_right: '',
                creators: [],
                extra_metadata: {},
            });

            const isPublishing = ref(false);

            async function publishToZenodo(draft) {
                isPublishing.value = true;
                try {
                    const response = await axios.post(
                        await urls('notebook:publish-to-zenodo', [zenodoMetadata.id]),
                        {
                            ...zenodoMetadata,
                            draft,
                        },
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                );

                const success_message = draft 
                    ? `Draft saved to ${response.data.url ? `<a href="${response.data.url}" target="_blank">Zenodo</a>` : ""}`
                    : `Record published to ${response.data.url ? `<a href="${response.data.url}" target="_blank">Zenodo</a>` : ""}`;

                Notify.create({
                    message: success_message,
                    html: true,
                    type: "positive", 
                    timeout: 0,
                    icon: null,
                    actions: [
                        { icon: 'fa fa-times', color: 'white', round: true, handler: () => {} }
                    ]
                });

                showZenodoDialog.value = false;

                } catch (error) {
                    let error_message = "Failed to proceed";

                    if (error.response && error.response.data && error.response.data.message) {
                        error_message += `: ${error.response.data.message}`;
                    }
                    Notify.create({
                        message: error_message,
                        type: "negative"
                    })
                } finally {
                    isPublishing.value = false;
                }
            }

            return {
                versions, oldVersionId, getVersion, getVersions, dragStart, dragOver,
                getLink, latestLink, oldVersion, hideOldVersions, carousel, author, delRec, showVersion,
                showDiff, diffMode, commentsDialog: ref(false), commentsRefresh, commentsHide, commentsPersistent, 
                publishToZenodo, isPublishing, showZenodoDialog, hasFiles, zenodoMetadata, startZenodoUpload, uploadTypeOptions, 
                accessRightOptions, publicationTypeOptions, imageTypeOptions, licenseOptions, 
                fetchZenodoChoices, fetchZenodoLicenses, onLicenseSelect, fetchingLicenses, licenseSelectRef,
                confirmPublish, showPublishConfirm, selectedCreatorIndex, toggleSlectedCreator, addCreator, removeCreator, 
                onExtraMetadata, showAdvancedMetadata, extraMetadataFields, 
            }
        }
    }
</script>

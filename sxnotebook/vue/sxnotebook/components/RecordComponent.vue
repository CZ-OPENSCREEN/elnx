<template>
    <div v-if="!viewOnly" class="entry-buttons flex items-center grid-gap-025">
        <slot name="buttons-left"></slot>
        <q-btn dense flat color="sx-black" icon="far fa-history" v-if="record.versions > 1" class="relative-position">
            <!-- <div class="fs-08 fw-600 absolute" style="top: -4px; right: -2px">
                {{record.versions}}
            </div> -->
            <q-badge rounded floating class="fs-08 fw-600" color="sx-dark-black">
                {{record.versions}}
            </q-badge>
            <q-tooltip>Show history</q-tooltip>
            <q-menu @show="getVersions" @hide="versions=[]">
                <q-list>
                    <q-item>
                        <q-item-section>Previous record versions</q-item-section>
                    </q-item>
                    <q-item v-for="(v, index) in versions" clickable @click="getVersion(v.id)">
                        <q-item-section>#{{index + 1}}</q-item-section>
                        <q-item-section side>
                            <q-item-label>
                                {{new Date(v.created).toLocaleString()}}
                            </q-item-label>
                            <q-item-label caption>{{v.user}}</q-item-label>
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-btn>

        <q-btn dense flat color="warning" icon="far fa-edit" @click="$emit('reviseRecord', record)">
            <q-badge color="red" floating rounded v-if="record.has_concept"></q-badge>
            <q-tooltip>Edit record <template v-if="record.has_concept">(has concept)</template></q-tooltip>
        </q-btn>

    </div>
    <div class="timeline-record-content-wrapper q-pa-sm">
        <div class="timeline-record-content" v-html="record.latest.text" @mouseover="me" @mouseout="ml">
        </div>
        <q-menu
            anchor="top right" self="top right" :offset="[-10, -10]"
            :model-value="true" v-if="imgView!==null" :target="imgView" no-parent-event
            >
                <q-btn ref="imgViewButton" icon="fa fa-expand-alt" color="primary" size="sm" @click="enlargeImg" />
        </q-menu>
    </div>
    
    <div v-if="record.latest.files.length" class="q-mt-md" style="border-top: solid var(--sx-gray) 1px">
        <div v-if="imgFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray flex justify-between items-center">
                <div class="flex items-center">
                    <i class="far fa-images q-mr-sm"></i>
                    Images
                </div>
                <div class="flex grid-gap-025">
                    <q-btn v-for="it in imageThumbnails" 
                        size="sm"
                        color="primary"
                        :icon="'fas ' + it.icon"
                        :class="{'gt-sm': it.val == 'large'}"
                        @click="imageThumbnail=it.val" 
                        :disable="imageThumbnail==it.val">
                        <q-tooltip>{{ it.label }}</q-tooltip>
                    </q-btn>
                </div>
            </div>
        
            <div class="gallery-images d-grid items-center grid-gap-1 q-pa-md" :class="imageThumbnail" style="border-top: solid var(--sx-gray) 1px">
                <record-file :ref="f=>fileMap[f?.id]=f" :thumbnail="imageThumbnail" v-bind="f" :key="f.id" v-for="f in imgFiles"></record-file>
            </div>
        </div>
        
        <div v-if="otherFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray">
                <i class="far fa-file-alt q-mr-xs"></i>
                Attachments
            </div>
        
            <div class="other-attachments d-grid items-center grid-gap-1 q-pa-md" style="border-top: solid var(--sx-gray) 1px">
                <record-file thumbnail="small" v-bind="f" :key="f.id" v-for="f in otherFiles"></record-file>
            </div>
        </div>
    </div>
    
<!-- <div v-if="!viewOnly" class="entry-buttons flex items-center grid-gap-025">
        <slot name="buttons-left"></slot>
        <q-btn color="sx-black" icon="far fa-history" v-if="record.versions > 1" class="q-pl-sm q-pr-xs">
            <div class="sx-count bg-sx-white text-sx-black q-ml-sm q-py-xs lh-15">
                {{record.versions}}
            </div>
            <q-tooltip>Show history</q-tooltip>
            <q-menu @show="getVersions" @hide="versions=[]">
                <q-list>
                    <q-item>
                        <q-item-section>Previous record versions</q-item-section>
                    </q-item>
                    <q-item v-for="(v, index) in versions" clickable @click="getVersion(v.id)">
                        <q-item-section>#{{index + 1}}</q-item-section>
                        <q-item-section side>
                            <q-item-label>
                                {{new Date(v.created).toLocaleString()}}
                            </q-item-label>
                            <q-item-label caption>{{v.user}}</q-item-label>
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-btn>

        <q-btn color="warning" icon="far fa-edit" @click="$emit('reviseRecord', record)">
            <q-badge color="red" floating rounded v-if="record.has_concept"></q-badge>
            <q-tooltip>Edit record <template v-if="record.has_concept">(has concept)</template></q-tooltip>
        </q-btn>

    </div>
    <div class="timeline-record-content">
        <div class="timeline-record" v-html="record.latest.text" @mouseover="me" @mouseout="ml">
        </div>
        <q-menu
            anchor="top right" self="top right" :offset="[-10, -10]"
            :model-value="true" v-if="imgView!==null" :target="imgView" no-parent-event
            >
                <q-btn ref="imgViewButton" icon="fa fa-expand-alt" color="primary" size="sm" @click="enlargeImg" />
        </q-menu>
    </div>
    
    <div v-if="record.latest.files.length" class="q-mt-md" style="border-top: solid var(--sx-gray) 1px">
        <div v-if="imgFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray flex justify-between items-center">
                <div class="flex items-center">
                    <i class="far fa-images q-mr-sm"></i>
                    Images
                </div>
                <div class="flex grid-gap-025">
                    <q-btn v-for="it in imageThumbnails" 
                        size="sm"
                        color="primary"
                        :icon="'fas ' + it.icon"
                        :class="{'gt-sm': it.val == 'large'}"
                        @click="imageThumbnail=it.val" 
                        :disable="imageThumbnail==it.val">
                        <q-tooltip>{{ it.label }}</q-tooltip>
                    </q-btn>
                </div>
            </div>
        
            <div class="gallery-images d-grid items-center grid-gap-1 q-pa-md" :class="imageThumbnail" style="border-top: solid var(--sx-gray) 1px">
                <record-file :ref="f=>fileMap[f?.id]=f" :thumbnail="imageThumbnail" v-bind="f" :key="f.id" v-for="f in imgFiles"></record-file>
            </div>
        </div>
        
        <div v-if="otherFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray">
                <i class="far fa-file-alt q-mr-xs"></i>
                Attachments
            </div>
        
            <div class="other-attachments d-grid items-center grid-gap-1 q-pa-md" style="border-top: solid var(--sx-gray) 1px">
                <record-file thumbnail="small" v-bind="f" :key="f.id" v-for="f in otherFiles"></record-file>
            </div>
        </div>
    </div> -->

    <q-dialog :model-value="oldVersion !== null" @hide="oldVersion=null">
        <q-card>
            <q-card-section>
                <div><h6 class="q-my-md">{{oldVersion.label}}</h6></div>
                <record-component view-only :record="{latest: oldVersion}"></record-component>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style>
    #timeline .timeline-record-content{
        overflow-x: auto;
    }

    #timeline .timeline-record-content img{
        max-width: 100% !important;
        height: auto !important;
    }

    #timeline .timeline-record-content *{
        max-width: 100% !important;
        /*overflow-x: auto !important;*/
    }

    .gallery-images.small, .other-attachments{
        grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    }

    .gallery-images.small > *{
        display: grid;
        grid-template-rows: 150px auto;
        overflow: hidden;
    }

    .gallery-images.large{
        grid-template-columns: repeat(2, 1fr);
        grid-gap: 1.5rem;    
    }
</style>

<style scoped>
    .entry-buttons{
        position: absolute;
        top: 1rem;
        right: 1rem;
        opacity: 0.7;
    }

    .entry-buttons:hover{
        opacity: 1;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs, computed} from "vue";
    import {urls} from "@screenx/core/utils";
    import RecordFile from "./RecordFile";
    import {extractUUIDs} from "./utils";

    export default {
        name: "RecordComponent",
        props: {
            record: Object,
            viewOnly: {
                type: Boolean,
                default: false,
            },
            
        },
        components: {RecordFile},
        emits: ["reviseRecord"],
        setup(props){
            const {record} = toRefs(props);
            const versions = ref([]);
            const oldVersion = ref(null);
            const imageThumbnails = [
                {"val": "small", "label": "Small", "icon": "fa-th"},
                {"val": "large", "label": "Larger", "icon": "fa-th-large"},
                {"val": null, "label": "Full", "icon": "fa-square"},
            ];

            let imageThumbnail = ref("small");

            async function getVersions(){
                versions.value = (await axios.get(
                    await urls("notebook:record-versions", [record.value.pk]),
                )).data.results;
            }

            async function getVersion(id){
                oldVersion.value = (await axios.get(
                    await urls("notebook:get-version", [id]),
                )).data.object;
            }


            /*const filesFiltered = function(){
                const res = [];
                const inText = extractUUIDs(record.value.latest.text);
                for(const f of record.value.latest.files){
                    if(!inText.has(f.id)){
                        res.push(f);
                    }
                }
                return res;
            };*/
            
            const imgFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(f.type.startsWith("image")){
                        res.push(f);
                    }
                }
                return res;
            });

            const otherFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(!f.type.startsWith("image")){
                        res.push(f);
                    }
                }
                return res;
            })

            const imgView = ref(null);
            const imgViewButton = ref(null);

            function me(evt){
                const t = evt.target;
                if(t.tagName == "IMG"){
                    imgView.value = t;
                }
            }

            function ml(evt){
                if(imgViewButton.value && evt.relatedTarget === imgViewButton.value.$el){
                }
                else{
                    imgView.value = null;
                }
            }

            const fileMap = ref({});

            function enlargeImg(){
                const uuids = extractUUIDs(imgView.value.src);
                if(uuids.size){
                    const uuid = [...uuids][0];
                    fileMap.value[uuid].fullScreen();
                    imgView.value = null;
                    // for(const i of imgFiles.value){
                    //     if(i.id == uuid){
                    //         // imageThumbnail.value = i;
                    //     }
                    // }

                }
            }

            return {
                versions, getVersions, getVersion, oldVersion, imgFiles, otherFiles, record, imageThumbnail, imageThumbnails,
                imgView, me, ml, imgViewButton, enlargeImg, fileMap
                /*filesFiltered*/
            }
        }
    }
</script>
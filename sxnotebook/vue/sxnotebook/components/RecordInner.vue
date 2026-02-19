<template>
    <div class="timeline-record-content-wrapper">
        <div v-if="record.latest.text.length" class="timeline-record-content q-ma-sm" v-html="record.latest.text" @mouseover="me" @mouseout="ml" @dblclick="$emit('reviseRecord', $event)">
        </div>
        <q-menu
            anchor="top right" self="top right" :offset="[-10, -10]" class="enlarge-img"
            :model-value="true" v-if="imgView!==null" :target="imgView" no-parent-event
            >
                <q-btn ref="imgViewButton" icon="fa fa-expand-alt" color="primary" size="sm" @click="enlargeImg" />
        </q-menu>
    </div>
    
    <div style="clear: both;"></div>
    
    <div v-if="fileTypes.length" class="q-mt-sm notebook-entry-files bg-sx-light-gray" style="box-shadow: rgba(0, 0, 0, 0.05) 0px 6px 24px 0px, rgba(0, 0, 0, 0.08) 0px 0px 0px 1px;">
        <div class="flex">
            <!-- <i class="far fa-file fs-12 text-sx-white bg-sx-dark-gray items-center" style="padding: 0.5rem 0.75rem; display: flex;">
                <q-tooltip>Attachments</q-tooltip>
            </i> -->
            <div class="flex items-center grid-gap-025 q-ma-sm">
                <q-btn v-for="ft in fileTypes" :key="ft.label" class="fs-08 q-px-sm" unelevated :color="ft.show ? 'sx-dark-green' : 'primary'" left-label @click="toggleFT(ft)">
                    <i class="fas fs-1 q-mr-sm" :class="ft.iconBtn || ft.icon"></i>
                    {{ft.labelBtn}}
                    <div class="q-ml-sm sx-badge bg-sx-white text-sx-black" v-if="ft.files?.length">{{ ft.files.length }}</div>
                    <q-tooltip>Toggle {{ft.labelTooltip}}</q-tooltip>
                </q-btn>
            </div>
        </div>
        
        <template v-for="ft in fileTypes" :key="ft.label" v-if="!metaCategory.show">   
            <file-gallery
                v-if="ft.show" :label="ft.label" :files="ft.files" :icon="ft.icon" v-bind="ft.galleryCfg" style="border-top: solid #d2d2d2 1px"
            />
        </template>
        
        <div class="q-pa-md" v-if="metaCategory.show" style="border-top: solid #d2d2d2 1px">
            <div style="max-width: 500px;">
                <component :is="metaComponent" no-header no-edit :model-value="record.latest.metadata"></component>
            </div>
        </div>

        <record-file :img-files="noGallery ? null : imgFiles" fullscreen-only v-bind="imgFs" v-if="imgFs" @fullscreen="fsClose"></record-file>
    </div>
</template>

<style>
    #notebook-entries .timeline-record-content{
        overflow-x: auto;

        /* try to prevent content escaping from its container */
        contain: content;
        position: relative;
    }

    #notebook-entries .timeline-record-content img:not([width]):not([height]){
        max-width: 100% !important;
        height: auto !important;
    }

    #notebook-entries .timeline-record-content *{
        max-width: 100% !important;
    }

    .gallery-images.small, .other-attachments, .pdfs.small{
        grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    }

    .other-attachments{
        gap: 0.5rem;
    }

    .pdfs.full embed{
        height: 80vh;
    }

    .gallery-images, .pdfs{
        gap: 1rem;
        padding: 1rem 0.5rem;
    }

    .gallery-images.full, .pdfs.full{
        gap: 0.5rem;
        padding: 0.5rem 0rem;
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
    @media print {
        .notebook-entry-files{
            display: none;
        }
    }
</style>

<script>
    // import RecordMetadata from "./RecordMetadata.vue";
    import {ref, toRefs, computed, defineAsyncComponent} from "vue";
    import RecordFile from "./RecordFile.vue";
    import FileGallery from "./FileGallery.vue";
    import {extractUUIDs} from "./utils.js";

    export default {
        props: {
            record: Object,
            noGallery: {
                type: Boolean,
                default: false,
            }
        },
        components: {RecordFile, FileGallery},
        emits: ['reviseRecord'],
        setup(props, { emit }){
            const metaComponent = defineAsyncComponent(function(){
                return import("./RecordMetadata")
            });
            const {record, noGallery} = toRefs(props);

            const imgFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(f.type.startsWith("image") && f.thumbnails){
                        res.push(f);
                    }
                }
                return res;
            });

            const _fileTypes = ref([
                {
                    label: "PDF", icon: "fa-file-pdf",
                    show: record.value.latest.text.length < 150 ? true : false,
                    labelBtn: "PDF", labelTooltip: "PDF attachments", galleryCfg: {
                        thumbnails: ['small', 'full'], thumbnail: 'full', bodyClass: "pdfs",
                    }, files: [],
                    fileFilter(f){
                        return f.type.includes("pdf")
                    }
                },
                {
                    label: "Images", icon: "fa-images", iconBtn: "fa-file-image", show: false,
                    labelBtn: "Images", labelTooltip: "image attachments", galleryCfg: {
                        bodyClass: "gallery-images", imgFiles: noGallery.value ? null : imgFiles
                    }, files: [],
                    fileFilter(f){
                        return f.type.startsWith("image")
                    }
                },
                {
                    label: "Attachments", icon: "fa-file-alt", show: false,
                    labelBtn: "Other attachments", labelTooltip: "other attachments", galleryCfg: {
                        thumbnails: null, bodyClass: "other-attachments"
                    }, files: [],
                    fileFilter(f){
                        return true;
                    }
                },
            ]);

            const metaCategory = ref({
                label: "Metadata", icon: "fa-list", show: false,
                labelBtn: "Metadata", labelTooltip: "Metadata",
                galleryCfg: {thumbnails: null},
            });
            for(const f of record.value.latest.files){
                let stop = false;
                for(const ft of _fileTypes.value){
                    if(ft.fileFilter(f)){
                        ft.files.push(f);
                        stop = true;
                        break;
                    }
                }
                if(stop){
                    continue;
                }
            }

            const fileTypes = computed(function(){
                const res = _fileTypes.value.filter(function(ft){
                    return ft.files.length > 0;
                });
                if(record.value.latest.metadata){
                    res.push(metaCategory.value);
                }

                return res; 
            });

            const imgMap = computed(function(){
                const res = {};
                for(const img of imgFiles.value){
                    res[img.id] = img;
                }
                return res;
            });

            const imgView = ref(null);
            const imgViewButton = ref(null);

            /*function reviseRecord(evt){
                emit('reviseRecord', evt);
            }*/

            function getImg(src){
                const uuids = extractUUIDs(src);
                if(uuids.size){
                    const uuid = [...uuids][0];
                    return imgMap.value[uuid]
                }
            }

            function me(evt){
                const t = evt.target;
                if(t.tagName == "IMG"){
                    const img = getImg(t.src);
                    if(img){
                        imgView.value = t;
                    }
                }
            }

            function ml(evt){
                if(imgViewButton.value && evt.relatedTarget === imgViewButton.value.$el){
                }
                else{
                    imgView.value = null;
                }
            }

            function toggleFT(ft){
                if(ft.show){
                    ft.show = false;
                }
                else{
                    fileTypes.value.forEach(x => x.show = false);
                    ft.show = true;
                }
            }

            // const fileMap = ref({});
            const imgFs = ref(null);

            function enlargeImg(){
                imgFs.value = getImg(imgView.value.src) || null;
            }

            function fsClose(val){
                if(!val){
                    imgFs.value = null;
                }
            }

            return {
                imgFiles, imgView, me, ml, imgViewButton, enlargeImg, fsClose, imgFs, fileTypes, toggleFT, metaCategory,
                metaComponent
            };
        }
    }
</script>

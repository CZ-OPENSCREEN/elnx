<template>
    <div class="timeline-record-content-wrapper">
        <div v-if="record.latest.text.length" class="timeline-record-content q-pa-sm" v-html="record.latest.text" @mouseover="me" @mouseout="ml">
        </div>
        <q-menu
            anchor="top right" self="top right" :offset="[-10, -10]"
            :model-value="true" v-if="imgView!==null" :target="imgView" no-parent-event
            >
                <q-btn ref="imgViewButton" icon="fa fa-expand-alt" color="primary" size="sm" @click="enlargeImg" />
        </q-menu>
    </div>
    
    <div style="clear: both;"></div>
    <div v-if="record.latest.files.length" class="q-pt-sm q-mt-md notebook-entry-files" style="border-top: solid var(--sx-gray) 1px">
        <div class="flex grid-gap-025">
            <q-btn v-for="ft in fileTypes" :key="ft.label" class="fs-08 q-px-sm" :color="ft.show ? 'sx-dark-blue' : 'primary'" left-label @click="ft.show = !ft.show">
                <i class="fas fs-1 q-mr-sm" :class="ft.iconBtn || ft.icon"></i>
                {{ft.labelBtn}}
                <div class="q-ml-sm sx-badge bg-sx-white text-sx-black">{{ ft.files.length }}</div>
                <q-tooltip>Toggle {{ft.labelTooltip}} attachments</q-tooltip>
            </q-btn>
        </div>
        <template
            v-for="ft in fileTypes" :key="ft.label"
        >
            <file-gallery 
                v-if="ft.show" :label="ft.label" :files="ft.files" :icon="ft.icon" v-bind="ft.galleryCfg"
            />
        </template>

        <record-file fullscreen-only v-bind="imgFs" v-if="imgFs" @fullscreen="fsClose"></record-file>
    </div>
</template>

<style>
    #notebook-entries .timeline-record-content{
        overflow-x: auto;
    }

    #notebook-entries .timeline-record-content img{
        max-width: 100% !important;
        height: auto !important;
    }

    #notebook-entries .timeline-record-content *{
        max-width: 100% !important;
    }

    .gallery-images.small, .other-attachments, .pdfs.small{
        grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    }

    .pdfs.full embed{
        height: 80vh;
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
    import {ref, toRefs, computed} from "vue";
    import RecordFile from "./RecordFile";
    import FileGallery from "./FileGallery";
    import {extractUUIDs} from "./utils";

    export default {
        props: {
            record: Object,
        },
        components: {RecordFile, FileGallery},
        setup(props){
            const {record} = toRefs(props);
            const _fileTypes = ref([
                {
                    label: "PDFS", icon: "fa-file-pdf",
                    show: record.value.latest.text.length < 150 ? true : false,
                    labelBtn: "PDF", labelTooltip: "PDF", galleryCfg: {
                        thumbnails: ['small', 'full'], thumbnail: 'full', bodyClass: "pdfs",
                    }, files: [],
                    fileFilter(f){
                        return f.type.includes("pdf")
                    }
                },
                {
                    label: "Images", icon: "fa-images", iconBtn: "fa-file-image", show: false,
                    labelBtn: "Images", labelTooltip: "image", galleryCfg: {
                        bodyClass: "gallery-images"
                    }, files: [],
                    fileFilter(f){
                        return f.type.startsWith("image")
                    }
                },
                {
                    label: "Attachments", icon: "fa-file-alt", show: false,
                    labelBtn: "Other attachments", labelTooltip: "other", galleryCfg: {
                        thumbnails: null, bodyClass: "other-attachments"
                    }, files: [],
                    fileFilter(f){
                        return true;
                    }
                },
            ]);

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
                return _fileTypes.value.filter(function(ft){
                    return ft.files.length > 0;
                })
            });

            const imgFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(f.type.startsWith("image")){
                        res.push(f);
                    }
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
                imgFiles, imgView, me, ml, imgViewButton, enlargeImg, fsClose, imgFs, fileTypes,
            }
        }
    }
</script>
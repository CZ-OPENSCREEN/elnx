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
            <q-btn class="fs-08 q-px-sm" :color="showPDFAttachments ? 'sx-dark-blue' : 'primary'" left-label v-if="pdfFiles.length" @click="showPDFAttachments = !showPDFAttachments">
                <i class="fas fa-file-pdf fs-1 q-mr-sm"></i>
                PDF
                <div class="q-ml-sm sx-badge bg-sx-white text-sx-black">{{ pdfFiles.length }}</div>
                <q-tooltip>Toggle PDF attachments</q-tooltip>
            </q-btn>

            <q-btn class="fs-08 q-px-sm" :color="showImageAttachments ? 'sx-dark-blue' : 'primary'" left-label v-if="imgFiles.length" @click="showImageAttachments = !showImageAttachments">
                <i class="fas fs-1 fa-file-image q-mr-sm"></i>
                Images
                <div class="q-ml-sm sx-badge bg-sx-white text-sx-black">{{ imgFiles.length }}</div>
                <q-tooltip>Toggle image attachments</q-tooltip>
            </q-btn>
            
            <q-btn class="fs-08 q-px-sm" :color="showAttachments ? 'sx-dark-blue' : 'primary'" left-label v-if="otherFiles.length" @click="showAttachments = !showAttachments">
                <i class="fas fs-1 fa-file-alt q-mr-sm"></i>
                Other attachments
                <div class="q-ml-sm sx-badge bg-sx-white text-sx-black">{{ otherFiles.length}}</div>
                <q-tooltip>Toggle other attachments</q-tooltip>
            </q-btn>
        </div>

        <div v-if="showImageAttachments && imgFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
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
                        :class="{'gt-sm': it.val == 'full'}"
                        @click="imageThumbnail=it.val" 
                        :disable="imageThumbnail==it.val">
                        <q-tooltip>{{ it.label }}</q-tooltip>
                    </q-btn>
                </div>
            </div>
        
            <div class="gallery-images d-grid items-center grid-gap-1 q-pa-md" :class="imageThumbnail" style="border-top: solid var(--sx-gray) 1px">
                <record-file :thumbnail="imageThumbnail" v-bind="f" :key="f.id" v-for="f in imgFiles"></record-file>
            </div>
        </div>

        <div v-if="showPDFAttachments && pdfFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray flex justify-between items-center">
                <div class="flex items-center">
                    <i class="far fa-file-pdf q-mr-sm"></i>
                    PDFS
                </div>
                <div class="flex grid-gap-025">
                    <q-btn v-for="pt in pdfThumbnails" 
                        size="sm"
                        color="primary"
                        :icon="'fas ' + pt.icon"
                        :class="{'gt-sm': pt.val == 'large'}"
                        @click="pdfThumbnail=pt.val" 
                        :disable="pdfThumbnail==pt.val">
                        <q-tooltip>{{ pt.label }}</q-tooltip>
                    </q-btn>
                </div>
            </div>
        
            <div class="pdfs d-grid items-center grid-gap-1 q-pa-md" style="border-top: solid var(--sx-gray) 1px" :class="pdfThumbnail">
                <record-file v-bind="f" :key="f.id" v-for="f in pdfFiles"></record-file>
            </div>
        </div>
        
        <div v-if="showAttachments && otherFiles.length" class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
            <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray">
                <i class="far fa-file-alt q-mr-xs"></i>
                Attachments
            </div>
        
            <div class="other-attachments d-grid items-center grid-gap-1 q-pa-md" style="border-top: solid var(--sx-gray) 1px">
                <record-file thumbnail="small" v-bind="f" :key="f.id" v-for="f in otherFiles"></record-file>
            </div>
        </div>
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
    import {extractUUIDs} from "./utils";

    export default {
        props: {
            record: Object,
        },
        components: {RecordFile},
        setup(props){
            const {record} = toRefs(props);
            const imageThumbnails = [
                {"val": "small", "label": "Small", "icon": "fa-th"},
                {"val": "large", "label": "Larger", "icon": "fa-th-large"},
                {"val": "full", "label": "Full", "icon": "fa-square"},
            ];

            const pdfThumbnails = [
                {"val": "small", "label": "Small", "icon": "fa-th"},
                /*{"val": "large", "label": "Larger", "icon": "fa-th-large"},*/
                {"val": "full", "label": "Full", "icon": "fa-square"},
            ];

            let imageThumbnail = ref("small");
            let pdfThumbnail = ref("full");

            const showImageAttachments = ref(false);
            const showPDFAttachments = ref(record.value.latest.text.length < 150 ? true : false)
            const showAttachments = ref(false);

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

            const pdfFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(f.type.includes("pdf")){
                        res.push(f);
                    }
                }
                return res;
            });

            const otherFiles = computed(function(){
                const res = [];
                for(const f of record.value.latest.files){
                    if(!f.type.startsWith("image") && !f.type.includes("pdf")){
                        res.push(f);
                    }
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
                imgFiles, pdfFiles, otherFiles, record, imageThumbnail, imageThumbnails, pdfThumbnails,
                pdfThumbnail, imgView, me, ml, imgViewButton, enlargeImg, showImageAttachments, // fileMap,
                showAttachments, showPDFAttachments, fsClose, imgFs
            }
        }
    }
</script>
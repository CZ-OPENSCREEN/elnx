<template>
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

<!-- <style scoped>
    .entry-buttons{
        position: absolute;
        top: 1rem;
        right: 1rem;
        opacity: 0.7;
    }

    .entry-buttons:hover{
        opacity: 1;
    }
</style> -->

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
                {"val": null, "label": "Full", "icon": "fa-square"},
            ];

            let imageThumbnail = ref("small");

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

                }
            }

            return {
                imgFiles, otherFiles, record, imageThumbnail, imageThumbnails,
                imgView, me, ml, imgViewButton, enlargeImg, fileMap
            }
        }
    }
</script>
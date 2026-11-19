<template>
    <div
        class="wrapper sx-shadow flex justify-center items-center" :style="{
            height: ftype == 'pdf' ? '100%' : 'max-content',
            width: imgw ? 'inherit' : 'fit-content',
            ...wrapperStyle
        }" :class="cursorClass" ref="wrapperRef">
        <template v-if="!fullscreenOnly">
            <template v-if="ftype=='img' && thumbnails">
                <img ref="imgRef" loading="lazy" :src="tnUrl" :alt="name" class="img q-ma-xs" :style="style" @click="imgClick"/>
                <div class="filename ellipsis q-px-sm">
                    <q-tooltip>{{ name }}</q-tooltip>
                    {{ name }}
                </div>
            </template>

            <template v-else-if="ftype=='pdf'">
                <embed :src="`${tnUrl}/${encodeURIComponent(name)}#view=FitV`" type="application/pdf" class="pdf" :style="style" />
                <div class="filename ellipsis q-px-sm">
                    <q-tooltip>{{ name }}</q-tooltip>
                    {{ name }}
                </div>
            </template>
            <a
                :href="tnUrl" target="_blank"
                class="position-relative flex items-center justify-center bg-sx-light-black full-width"
                v-else
            >
                <q-tooltip>{{ name }}</q-tooltip>
                <q-icon class="file-icon text-sx-white q-my-lg" :name="icon" />
                <div class="filename ellipsis q-px-sm text-center">
                    {{name}}
                </div>
            </a>

            <div class="opts flex grid-gap-025" v-if="!noOpts">
                <q-btn v-if="ftype == 'img' || ftype == 'video'" color="primary" icon="sym_o_download" type="a" :href="`${url}?download=1`" class="q-px-sm" size="sm">
                    <q-tooltip>Download file</q-tooltip>
                </q-btn>
                <q-btn
                    v-if="(ftype == 'img' && thumbnails) || ftype == 'pdf' || ftype == 'video'" 
                    color="primary" icon="sym_o_open_in_full" @click="fs=true" class="q-px-sm" size="sm"
                >
                    <q-tooltip>Full screen</q-tooltip>
                </q-btn>
                <q-btn v-if="isExcel || isHtml" icon="sym_o_search" @click="fs=true" color="primary" class="q-px-sm" size="sm"></q-btn>
                <q-btn v-if="isOffice" icon="sym_o_search" @click="previewOffice" color="primary" class="q-px-sm" size="sm"></q-btn>
            </div>
        </template>
        <q-dialog
            v-model="fs" v-bind="dialogSize" @show="$emit('fullscreen', true)" :class='{"dialog-transparent": opacity}'
            @hide="$emit('fullscreen', false); officePreviewLoaded=false" :position="dialogPos"
        >
            <q-card :style="dialogCardStyle">
                <dialog-header>
                    View file {{fileName}}
                    <template #right>
                        <q-btn icon="sym_o_visibility" flat @mouseenter="opacity=true" @mouseleave='opacity=false'></q-btn>
                        <q-btn icon="sym_o_menu" flat>
                            <q-tooltip>Window options</q-tooltip>
                            <q-menu ref="windowMenu">
                                <div style="min-width: 200px;">
                                    <q-list>
                                        <q-item-label header>
                                            Window position
                                        </q-item-label>
                                        <q-item>
                                            <q-item-section>
                                                <table>
                                                    <tbody>
                                                        <tr>
                                                            <td></td>
                                                            <td>
                                                                <q-btn @click="updateWindowPosition('top')" icon="sym_o_arrow_upward" flat></q-btn>
                                                            </td>
                                                            <td></td>
                                                        </tr>
                                                        <tr>
                                                            <td>
                                                                <q-btn @click="updateWindowPosition('left')" icon="sym_o_arrow_back" flat></q-btn>
                                                            </td>
                                                            <td>
                                                                <q-btn @click="updateWindowPosition('standard')" icon="sym_o_check_box_outline_blank" flat></q-btn>
                                                            </td>
                                                            <td>
                                                                <q-btn @click="updateWindowPosition('right')" icon="sym_o_arrow_forward" flat></q-btn>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td></td>
                                                            <td>
                                                                <q-btn @click="updateWindowPosition('bottom')" icon="sym_o_arrow_downward" flat></q-btn>
                                                            </td>
                                                            <td></td>
                                                        </tr>
                                                    </tbody>
                                                </table>
                                            </q-item-section>
                                        </q-item>
                                        <!-- <q-item v-for="pos in poss" clickable :active="pos==dialogPos" @click="updateWindowPosition(pos)">
                                            <q-item-section>
                                                {{pos}}
                                            </q-item-section>
                                        </q-item> -->
                                    </q-list> 
                                    <div class="q-py-sm q-px-md" v-if="dialogPos != 'standard'">
                                        <q-field label="Window size" :stack-label="true">
                                            <template #control>
                                                <q-slider v-model="dsize" :min="25" :max="75"></q-slider>
                                            </template>
                                        </q-field>
                                    </div>
                                </div>
                            </q-menu>
                        </q-btn>
                    </template>
                </dialog-header>
                <q-card-section v-if="isExcel">
                    <excel-view :fileId="id"></excel-view>
                </q-card-section>
                <q-card-section v-else-if="isOffice" class="wrapper-card-section">
                    <!-- q-banner class="bg-sx-light-gray" v-if="previewError">
                        <template #avatar>
                            <q-icon name="sym_o_warning" color="negative"></q-icon>
                        </template>
                        {{previewError}}
                    </q-banner> -->
                    <embed
                        v-if="officePreviewUrl" :src="`${officePreviewUrl}/${encodeURIComponent(name)}#view=FitV`" 
                        type="application/pdf" class="pdf" :style="style" @load="officePreviewLoaded=true"
                    />
                    <q-inner-loading :showing="!officePreviewLoaded" label="Generating office document preview..."></q-inner-loading>
                </q-card-section>
                <q-card-section v-else-if="isHtml" class="wrapper-card-section">
                    <iframe :src="url"
                            sandbox="allow-scripts"
                            style="width: 100%; height: 100%" />
                </q-card-section>


                <q-card-section v-else-if="isVideo" class="flex justify-center">
                    <video controls autoplay width="640">
                        <source :src="url" :type="type" @error="videoError">
                        Your browser does not support the video tag.
                    </video>
                </q-card-section>
                
                <q-card-section class="wrapper-card-section" v-else>
                    <q-carousel v-if="imgFiles && imgFiles.length"
                        v-model="imgId" ref="carousel"
                        transition-prev="slide-right"
                        transition-next="slide-left"
                        animated
                        swipeable
                        navigation
                        arrows
                        height="100%"
                        control-color="primary"
                        class="rounded-borders"
                    >
                        <q-carousel-slide v-for="imgFile in imgFiles" :key="imgFile.id" :name="imgFile.id">
                            <record-file :name="imgFile.name" :type="imgFile.type" :url="imgFile.url" full-size no-opts :thumbnails="imgFile.thumbnails"></record-file>
                        </q-carousel-slide>
                        
                    </q-carousel>
                    <record-file v-else :name="name" :type="type" :url="url" full-size no-opts :thumbnails="thumbnails"></record-file>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<style scoped>
    .q-dialog .img{
        max-width: unset;
    }

    .img{
        max-width: calc(100vw - 176px);
        overflow-x: auto;
    }

    @media (min-width: 768px){

        .img{
            max-width: calc(100vw - 550px);
            overflow-x: auto;
        }
    }

    .filename{
        position: absolute;
        bottom: 0px;
        left: 0px;
        width: 100%;
        font-size: 0.6rem;
        font-style: italic;
        font-weight: 500;
        color: white;
        background-color: #444444cc;
    }

    .filename a{
        color: white;
    }

    .file-icon{
        font-size: 3rem;
    }

    .wrapper{
        position: relative;
    }

    .opts{
        position: absolute;
        top: 0.25rem;
        right: 0.25rem;
        visibility: hidden;
    }

    .wrapper:hover .opts{
        visibility: visible;
    }

    .wrapper-card-section{
        height: calc(100% - 50px);
    }

    .cursor-zoom-in{
        cursor: zoom-in;
    }

    .cursor-zoom-out{
        cursor: zoom-out;
    }


</style>

<style>
    .dialog-transparent.dialog-transparent{
        opacity: .2 !important;
        transition: opacity .5s;
    }

</style>

<script>
    import {ref, toRefs, computed, watch, onBeforeUnmount, useTemplateRef, nextTick} from "vue";
    import {Notify} from "quasar";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import {urls} from "@screenx/core/utils.js";
    import ExcelView from "./ExcelView.vue";
    import {fileType2icon} from "./utils";

    export default {
        props: {
            name: String,
            type: String,
            url: String,
            id: String,
            fullSize: {
                type: Boolean,
                default: false
            },
            noOpts: {
                type: Boolean,
                default: false
            },
            thumbnail: String,
            thumbnails: Object,
            fullscreenOnly: {
                type: Boolean,
                default: false,
            },
            imgFiles: Array,
        },
        name: "RecordFile",
        emits: ["fullscreen"],
        inheritAttrs: false,
        components: {DialogHeader, ExcelView},
        setup(props){
            const {type, fullSize, thumbnail, thumbnails, url, fullscreenOnly, id, imgFiles, name} = toRefs(props);
            // const type2icon = {
            //     "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "fa-file-excel",
            //     "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "fa-file-word",
            //     "application/vnd.openxmlformats-officedocument.presentationml.presentation": "fa-file-powerpoint",
            //     "text/csv": "fa-file-csv",
            //     "application/pdf": "fa-file-pdf",
            //     "text/html": "fa-file-code",
            // };

            // let icon = type2icon[type.value] || "fa-file";
            const windowMenu = useTemplateRef("windowMenu");
            const icon = fileType2icon(type.value);
            const ftype = ref("other");
            const mt = type.value.split("/")[0];
            if(type.value == "application/pdf"){
                ftype.value = "pdf";
            }
            else if(mt == "image"){
                ftype.value = "img";
                // icon = "fa-file-image"
            }
            else if(mt == "video"){
                ftype.value = "video"
                // icon = "fa-video";
            }

            const isVideo = computed(function(){
                return mt == "video";
            });

            const imgw = ref(true);
            const style = computed(function(){
                if(fs.value && isOffice.value){
                    return {
                        height: "100%",
                        width: "100%",
                    }
                }
                if(fullSize.value){
                    const ret = {};
                    if(imgw.value){
                        // ret.width = "100%";
                        ret.height = 'fit-content';
                        ret.width = 'fit-content';
                        ret['max-width'] = "100%";
                    }
                    if(ftype.value == "pdf"){
                        ret.height = "100%";
                        ret.width = "100%";
                    }
                    else{

                    }
                    return ret;
                }
                if(ftype.value == "pdf"){
                    return {
                        width: "100%",
                        /*height: "500px",*/
                    }
                }
                // else if(ftype.value == "img"){
                //     return {
                //         width: "50%",
                //     }
                // }
            });

            const wrapperStyle = computed(function(){
                const ret = {};
                if(mt == "image" && !thumbnails.value){
                    ret.display = "block";
                }
                return ret;

            });

            const tnUrl = computed(function(){
                if(thumbnail.value && thumbnails.value){
                    const res = thumbnails.value[thumbnail.value];
                    if(res){
                        return res;
                    }
                }
                // console.log(thumbnails.value);
                return thumbnails.value?.full || url.value;
            });

            const fs = ref(fullscreenOnly.value);

            const cursorClass = computed(function(){
                if(zoomable.value && fullSize.value && ftype.value == "img"){
                    return `cursor-zoom-${imgw.value ? 'in' : 'out'}`;
                }
                return "";
            });

            // const excelView = ref(false);
            const _preview = new Set([
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "application/vnd.oasis.opendocument.spreadsheet", // LibreOffice .ods
                "text/csv",
            ])
            const _preview_office = new Set([
                "application/msword",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/vnd.oasis.opendocument.text",
                "application/vnd.ms-powerpoint",
                "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                "application/vnd.oasis.opendocument.presentation",
            ])

            const isExcel = computed(function(){
                return _preview.has(type.value) || name.value.toLowerCase().endsWith(".csv");
            });

            const isOffice = computed(function(){
                return _preview_office.has(type.value);
            });

            const isHtml = computed(() => type.value == "text/html")

            const officePreviewUrl = ref("");

            async function previewOffice(){
                fs.value = true;
                if(!officePreviewUrl.value){
                    officePreviewUrl.value = await urls("notebook:preview-office", [id.value]);
                }
            }
            const officePreviewLoaded = ref(false);


            const zoomable = ref(false);
            const wrapperRef = ref(null);
            const imgRef = ref(null);

            function imgClick(){
                if(zoomable.value){
                    imgw.value = !imgw.value;
                }
            }

            function zoomCheck(){
                if(imgRef.value.naturalWidth > wrapperRef.value.offsetWidth){
                    zoomable.value = true;
                }
            }

            const watcher = watch(imgRef, function(){
                if(imgRef.value){
                    if(imgRef.value.complete){
                        zoomCheck();
                    }
                    else{
                        imgRef.value.addEventListener("load", zoomCheck, {once: true});
                    }
                    watcher();
                }
            }, {immediate: true});

            function videoError(){
                Notify.create({
                    message: "This video format is not supported by your borowser",
                    type: "negative",
                });
                fs.value = false;
            }

            const imgId = ref(id.value);

            const fileName = computed(function(){
                if(imgFiles.value){
                    for(const f of imgFiles.value){
                        if(f.id == imgId.value){
                            return f.name;
                        }
                    }
                }
                return name.value;
            });

            const carousel = ref(null);

            function arrowSlide(evt){
                switch(evt.key){
                    case "ArrowLeft":
                        carousel.value.previous();
                        break;
                    case "ArrowRight":
                        carousel.value.next();
                        break;

                }
            }

            const dsize = ref(50);
            const poss = ref([
                "standard", "top", "right", "bottom", "left"
            ]);

            const dialogFh = computed(function(){
                return ["left", "right"].includes(dialogPos.value);
            });

            const dialogPos = ref("standard");
            const dialogSize = computed(function(){
                if(dialogPos.value == "standard"){
                    return {fullHeight: true, fullWidth: true};
                }
                else if(dialogFh.value){
                    return {fullHeight: true, seamless: true};
                }
                else{
                    return {fullWidth: true, seamless: true};
                }
            });

            const dialogCardStyle = computed(function(){
                if(dialogPos.value != "standard"){
                    if(dialogFh.value){

                        return {
                            "max-width": "80vw",
                            "width": `${dsize.value}vw`,
                        }
                    }
                    else{
                        return {
                            "max-height": "80vh",
                            "height": `${dsize.value}vh`,
                        }
                    }
                }
            });

            watch(carousel, function(val){
                if(val){
                    window.addEventListener("keydown", arrowSlide);
                }
            });

            onBeforeUnmount(function(){
                window.removeEventListener("keydown", arrowSlide);
            });

            async function updateWindowPosition(pos){
                dialogPos.value = pos;
                await nextTick();
                windowMenu.value.updatePosition();

            }

            // function officePreviewError(evt){
            //     previewError.value = "Error vole";
            //     console.log("yo");
            // }

            // const previewError = ref(null);
            // const previewEmbed = ref(null);

            // function test(evt){
            //     console.log(previewEmbed.value);
            //     officePreviewLoaded.value = true;
            // }

            return {
                ftype, style, fs, imgw, tnUrl, cursorClass, isExcel, icon, // fullScreen,
                wrapperRef, imgRef, imgClick, isVideo, videoError, imgId, fileName, carousel, wrapperStyle,
                officePreviewUrl, isOffice, isHtml, previewOffice, officePreviewLoaded, dsize, poss, dialogPos, dialogSize,
                updateWindowPosition, dialogCardStyle, opacity: ref(false),
                // officePreviewError, previewError, test, previewEmbed,
            }
        }
    }
</script>

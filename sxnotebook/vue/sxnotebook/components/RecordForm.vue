<template>
    <dialog-header no-bg-class class="bg-sx-black q-pr-none" :close-button="false">
        <div class="flex justify-between">
            <div class="fw-500 q-py-sm text-sx-white fs-12 flex items-center q-pl-sm">
                <slot name="title">
                    <template v-if="revision">
                        <q-icon class="q-mr-sm" name="far fa-edit" color="warning"></q-icon>
                        Revise record
                    </template>
                    <template v-else>
                        <q-icon class="q-mr-sm" name="fas fa-plus-circle" color="sx-dark-green"></q-icon>
                        New record
                    </template>
                </slot>
                <q-badge v-if="concept" class="q-ml-sm" color="sx-dark-green">
                    <q-icon name="fa fa-save"></q-icon>
                    <span class="q-ml-sm">{{conceptSaveTime}}</span>
                    <q-tooltip>Concept saved {{new Date(concept.modified).toLocaleString()}}</q-tooltip>
                </q-badge>
                <q-badge :color="lockInfo.locked ? 'sx-dark-green' : 'warning'" class="q-ml-sm">
                    <q-icon v-if="lockInfo.locked" name="fa fa-lock"  />
                    <q-icon name="fa fa-lock-open-alt" v-else />
                    <span v-if="lockInfo.locked" class="q-ml-sm">{{lockInfo.toUnlock}}</span>
                    <span v-else class="q-ml-sm">unlocked</span>
                    <q-tooltip v-if="lockInfo.locked">Record locked for others (or you from another window or device) for modifications</q-tooltip>
                    <q-tooltip>Record unlocked for modifications</q-tooltip>
                </q-badge>
            </div>
            
            <!-- label="Use camera" -->
            <div class="flex grid-gap-05 q-py-xs">
                <q-btn
                    v-if="!template"
                    size="sm" class="q-px-md" color="sx-dark-blue"
                    :loading="cameraLoading"
                    :disable="!cameraCheck || uploaderDisabled"
                >
                    <q-tooltip v-if="!cameraCheck || uploaderDisabled">Camera not detected</q-tooltip>
                    <q-tooltip v-else>Take a photo</q-tooltip>
                    <i class="fas fa-camera fs-15"></i>

                    <input @change="camera"
                        type="file"
                        capture="environment"
                        accept="image/*"
                        ref="cameraInput"
                        style="overflow: hidden; position: absolute; top: 0; bottom: 0; left: 0; right: 0; opacity: 0; cursor: pointer;"
                        :disabled="!cameraCheck || uploaderDisabled"
                    />

                </q-btn>
                <q-btn
                    v-if="!template && ffmpeg" size="sm" class="q-px-md" color="sx-dark-blue" :loading="videoLoading"
                >
                    <q-tooltip>Upload and convert video</q-tooltip>
                    <i class="fas fa-video-plus fs-15"></i>
                    <input
                        type="file" accept="video/*" ref="videoInput" @change="videoInputChange" multiple
                        style="overflow: hidden; position: absolute; top: 0; bottom: 0; left: 0; right: 0; opacity: 0; cursor: pointer;"
                    >
                </q-btn>

                <q-btn size="sm" class="q-px-sm" v-if="concept" color="negative" @click="deleteConcept()" :disable="disableClose">
                    <q-tooltip>Delete concept</q-tooltip>
                    <i class="fas fa-trash-alt fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Delete</span>
                </q-btn>
                <q-btn size="sm" class="q-px-sm" color="sx-dark-gray" @click="handleClose" :disable="disableClose">
                    <q-tooltip>Close</q-tooltip>
                    <i class="fas fa-times-circle fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Close</span>
                </q-btn>
                <q-btn size="sm" class="q-px-sm" color="sx-dark-green"
                    @click="saveEntry()" :disable="disableClose" :loading="savingConcept.value || saving.value"
                >
                    <q-tooltip>Save record</q-tooltip>
                    <i class="fas fa-check-circle fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Save</span>
                </q-btn>
            </div>
        </div>
    </dialog-header>

    <form ref="formEl" class="q-pa-md" style="height: calc(100% - 50px)">
        <q-input 
            outlined dense
            v-bind="fields.label"
            :onUpdate:modelValue="saveConcept"
            class="bg-sx-white q-mt-sm q-mb-md"/>
        
        <div id="record-form-body" class="sx-form d-grid grid-md-col-4 grid-gap-1" style="height: calc(100% - 64px);">
            <tiny-mce
                class="grid-md-col-span-3 full-width full-height" ref="editor"
                @drop="dropCapture"
                @dragstart="dragStartCapture"
                @dragend="dragEndCapture"
                @paste="handlePaste"
                @tex="openTex"
                @dblclick="handleDblClick"
                @sanitize-content="sanitizeContent"
                @insert-image="insertImageDialog"
                @use-template="templateDialog=true"
                @paste-as="pasteAs"
                @draw-mol="drawDialog=true"
                :model-value="fields.text.modelValue"
                :onUpdate:modelValue="updateConcept(fields.text['onUpdate:modelValue'])"
                :name="fields.text.name" @ready="editorReady(conceptScrollTo)" :templates="!template"
                style="min-height: 500px; min-width: 350px"
                ></tiny-mce>
            <div id="record-form-left" style="min-width: 350px;">
                <div class="d-grid grid-gap-05">
                    <template v-if="!template">
                        <tag-widget
                            v-bind="fields.tags" :onUpdate:modelValue="saveConcept" reset
                            :autocomplete-filter="{record__project: project.id, latest: true, record__deleted__isnull: true}"
                        />

                        <q-uploader
                            v-model="files" ref="uploader"
                            outlined flat
                            class="full-width q-mt-sm" label="Drag & drop files here"
                            style="border: solid #d2d2d2 1px"
                            auto-upload  multiple batch max-files="5"
                            :url="uploadUrl"
                            :form-fields="[
                                {
                                    name: 'csrfmiddlewaretoken',
                                    value: csrf,
                                },
                                {
                                    name: 'record',
                                    value: revision?.pk || null,
                                },
                                {
                                    name: 'concept',
                                    value: concept?.pk || null,
                                }
                            ]"
                            field-name="files"
                            :max-file-size="25 * (1024**2)"
                            @rejected="filesRejected"
                            @uploaded="filesUploaded"
                            :disable="uploaderDisabled"
                        />
                    </template>
                    <template v-else>
                        <q-toggle v-bind="fields.public"></q-toggle>
                        <model-autocomplete v-bind="fields.user_groups"></model-autocomplete>
                    </template>

                    <div v-if="recFiles.length" class="bg-sx-gray q-pa-sm q-mb-md">
                        <div class="d-grid grid-gap-05 overflow-400" style="grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));">
                            <div :key="rf.id" v-for="(rf, idx) in recFiles"
                                class="flex column items-center relative-position record-file q-py-sm rounded-borders"
                                :class="rf.type == 'image/svg+xml' ? 'bg-white text-black' : 'bg-sx-black text-sx-white'"
                                v-bind="tileProps(rf)"
                            >
                                <div class="file-buttons text-sx-white">
                                    <q-btn
                                        v-if="rf.type.split('/')[0] == 'image' && rf.thumbnails"
                                        icon="fa fa-file-edit" size="sm" flat dense
                                        class="view-file-button" @click="editImage(rf, true)"
                                    >
                                        <q-tooltip>Edit image</q-tooltip>
                                    </q-btn>
                                    <!-- <q-btn icon="fa fa-edit" size="sm" flat dense>
                                        <q-tooltip>Rename file</q-tooltip>
                                    </q-btn> -->
                                    <q-btn v-if="viewable(rf)" icon="fa fa-search" size="sm" flat dense class="view-file-button" @click="viewFile = rf">
                                        <q-tooltip>View file</q-tooltip>
                                    </q-btn>
                            
                                    <q-btn icon="fa fa-times-circle" size="sm" flat dense class="rm-file-button" @click="removeFile(idx)">
                                        <q-tooltip>Remove file</q-tooltip>
                                    </q-btn>
                                </div>
                                
                                <img
                                    v-if="rf.thumbnails?.small" style="width: 90%"
                                    :onDragstart="thumbnailDragStart(rf)"
                                    @dragend="uploaderDisabled=false"
                                    :src="rf.thumbnails.small" :alt="rf.name"
                                >
                                <q-icon size="2rem" :name="fileType2icon(rf.type)" v-else />
                                <div class="ellipsis q-px-sm fs-07 text-center q-mt-sm full-width">
                                    {{rf.name}}
                                    <q-popup-edit v-model="rf.name" v-slot="scope" persistent>
                                        <h3>Rename file</h3>
                                        <q-input v-model="scope.value" autofocus style="min-width: 400px;" @keydown.enter="renameFile(scope, rf)"></q-input>
                                        <div class="flex justify-end">
                                            <div>
                                                <q-btn flat label="Cancel" @click="scope.cancel"></q-btn>
                                                <q-btn flat label="Save" @click="renameFile(scope, rf)"></q-btn>
                                            </div>
                                        </div>
                                    </q-popup-edit>
                                </div>
                                <q-tooltip>{{rf.name}}</q-tooltip>
                            </div>
                        </div>
                        <div class="fs-08 bg-sx-blue text-sx-white q-px-sm fw-500 full-width text-center" style="border-radius: 3px">
                            <i class="fas fa-info-circle"></i>
                            You can drag-&-drop images into the record's body
                        </div>
                    </div>
                    
                    <record-metadata v-if="!template"
                        :model-value="fields.metadata.modelValue || []"
                        @update:modelValue="fields.metadata['onUpdate:modelValue']($event); saveConceptNow();"
                    />
                </div>
            </div>
        </div>

        <input type="hidden" name="file" :value="rf.id" :key="rf.id" v-for="rf in recFiles" />

        <q-dialog :model-value="viewFile !== null" @hide="viewFile=null" full-height full-width >
            <q-card class="full-height">
                <dialog-header>Preview of file {{viewFile.name}}</dialog-header>
                <q-card-section style="height: calc(100% - 50px)">
                    <excel-view v-if="excelTypes.has(viewFile.type)" :fileId="viewFile.id"></excel-view>
                    <record-file v-else no-opts full-size v-bind="viewFile"></record-file>
                </q-card-section>
            </q-card>
        </q-dialog>

        <q-dialog v-model="fileInsertDialog" @show="imgFileValue=imgFiles[0]">
            <q-card>
                <dialog-header>Insert image</dialog-header>
                <q-card-section>
                    <q-select :options="imgFiles" v-model="imgFileValue">
                        <template #selected-item="{opt}">
                            <div class="flex">
                                <img :src="opt.thumbnails.small" :alt="opt.name">
                                <div>{{opt.name}}</div>
                            </div>
                        </template>
                        <template #option="{opt, itemProps}">
                            <q-item v-bind="itemProps">
                                <q-item-section>
                                    <img :src="opt.thumbnails.small" :alt="opt.name">
                                </q-item-section>
                                <q-item>
                                    {{opt.name}}
                                </q-item>
                            </q-item>
                        </template>
                    </q-select>
                </q-card-section>
                <q-card-section>
                    <q-btn-toggle :options="imgSizes" v-model="imgSize"></q-btn-toggle>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn color="primary" v-close-popup label="Close" />
                    <!-- <q-btn
                        color="primary" label="Annotate" @click="annotateImage(
                        imgFileValue, imgSize=='thumbnail')" v-close-popup
                    /> -->
                    <q-btn
                        color="primary" label="Edit" @click="editImage(
                        imgFileValue)" v-close-popup
                    />
                    <q-btn
                        color="primary" label="Insert" @click="insertImage(
                        imgFileValue, imgSize=='thumbnail')" v-close-popup
                    />
                </q-card-actions>
            </q-card>
        </q-dialog>

        <q-dialog v-model="nuDraw" full-width full-height>
            <q-card>
                <dialog-header>
                    Create drawing
                    <template #right>
                        <q-btn icon="fa fa-expand-wide" flat @click="miniPaintFullscreen">
                            <q-tooltip>Fullscreen</q-tooltip>
                        </q-btn>
                    </template>
                </dialog-header>
                <q-card-section style="height: calc(100% - 102px);">
                    <q-inner-loading :showing="saveImageLoading"></q-inner-loading>
                    <iframe
                        class="full-height full-width" src="/static/miniPaint/index.html" frameborder="0"
                        ref="miniPaintRef"
                    ></iframe>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn :disable="saveImageLoading" color="primary" label="Cancel" @click="nuDraw=false"></q-btn>
                    <q-btn :disable="saveImageLoading" color="primary" label="Save and insert" @click="saveImage(true)"></q-btn>
                    <q-btn :disable="saveImageLoading" color="primary" label="Save" @click="saveImage()"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <q-dialog v-model="texEdit" style="z-index: 6002;" @hide="closeTex">
            <tex-edit style="min-width: 800px; min-height: 300px;" @insert-tex="insertTex" :value="texInitValue">
                <template #header>
                    <dialog-header>TeX Editor</dialog-header>
                </template>
            </tex-edit>
        </q-dialog>

        <q-dialog v-model="drawDialog" full-width full-height>
            <q-card>
                <dialog-header>Molecule drawer</dialog-header>
                <div class="mol-wrapper">
                    <div class="flex justify-end">
                    </div>
                </div>
                <q-card-section style="height: calc(100% - 102px);">
                    <q-inner-loading :showing="ketcherLoading"></q-inner-loading>
                    <iframe class="full-width full-height" ref="ketcherRef" src="/static/ketcher/index.html" frameborder="0" />
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn color="accent" label="Insert" @click="insertMol"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <!-- <record-templates-dialog v-model="templateDialog" use-button
        @use-template="insertTemplate" /> -->

        <component :is="RecordTemplatesDialog" only-record v-model="templateDialog" use-button
            @use-template="insertTemplate" />
    </form>
</template>

<style>
    @media (min-width: 768px){
        #record-form-left {
            max-width: 400px;
        }

        #record-form-body{
            grid-template-columns: repeat(3, 1fr) 380px;
        }
    }

    .mol-wrapper {
        display: flex;
        flex-direction: column;
/*        height: 100%;*/
    }

    .ketcher {
/*        min-height: 100%;*/
    }

    .q-editor__toolbar-group {
        display: flex;
        flex-wrap: wrap;
    }

    .q-editor__content{
        height: 90%;
    }

    #notebook-record-editor .multiple-columns-layout > div{
        border: solid #d2d2d2 1px;
        padding: 1rem;
    }

    #notebook-record-editor .multi-col-table td{
        border: dashed 2px gray ;
    }

</style>

<style scoped>
    .rm-file-button{
        /*position: absolute;
        top: 0rem;
        right: 0rem;*/
/*        z-index: 50;*/
        color: var(--sx-red);
    }

    .view-file-button{
/*        position: absolute;*/
        /*top: 1.5rem;
        right: 0rem;*/
        z-index: 50;
        color: "white";
    }

    .record-file{
        border: solid #D2D2D2 1px;
        max-width: 120px;
    }

    /*.record-file:hover .file-buttons{
        visibility: visible;
    }*/

    .file-buttons{
        position: absolute;
        top: 0;
        right: 0;
        z-index: 20;
        background-color: rgba(0, 0, 0, 0.6);
/*background-color: red;*/
/*        visibility: hidden;*/
    }

    .file-buttons>*{
        z-index: 50;
    }

</style>

<script>
    import {ref, toRefs, watch, defineAsyncComponent, computed, onBeforeUnmount} from "vue";
    import {Notify, Cookies} from "quasar";
    import axios from "axios";

    import DialogHeader from "@screenx/core/components/DialogHeader";
    import TagWidget from "@screenx/core/components/forms/TagWidget";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import {urls} from "@screenx/core/utils";

    import RecordFile from "./RecordFile";
    import recForm from "../composables/form";
    import ExcelView from "./ExcelView";
    import TexEdit from "./TexEdit";
    import {formatting, fontSize} from "../composables/editor";
    import editorUtils from "../composables/editor";
    import miniPaint from "../composables/miniPaint";
    import ketcher from "../composables/ketcher";
    import TinyMce from "./TinyMce";
    import RecordMetadata from "./RecordMetadata";
    import {fileType2icon} from "./utils";
    
    export default {
        props: {
            form: Object,
            project: Object,
            collection: Object,
            revision: Object,
            concept: Object,
            defaults: Object,
            template: {
                type: Boolean,
                default: false,
            },
            conceptScrollTo: {
                type: Object,
                default: null
            },
            ffmpeg: {
                type: Boolean,
                default: false,
            },
            recordLockDuration: Number
        },
        emits: ["cancel", "added", "revised", "update:concept", "editorFullscreen"],
        components: {
            RecordFile, DialogHeader, ExcelView, TexEdit, // EmojiPicker,
            TagWidget, TinyMce, ModelAutocomplete, RecordMetadata, // , RecordTemplatesDialog
        },
        inheritAttrs: false,
        setup(props, {emit}){
            const {
                form, project, collection, revision, recordLockDuration,
                concept, defaults, template, conceptScrollTo
            } = toRefs(props);

            const imgFileValue = ref(null);

            const editor = ref(null);
            // const svgEditor = ref(null);

            const editorToolbar = [
                ['left', 'right', 'center', 'justify'],
                [formatting, fontSize, 'unordered', 'ordered', 'twoColumns', 'textColor', 'highlightColor'],
                ['bold', 'italic', 'strike', 'underline', 'subscript', 'superscript', 'link'],
                ['undo', 'redo'],
                ['viewsource', 'fullscreen', 'resize', 'removeFormat', 'insertImage', 'insertTex', 'emoji'],
            ]


            const imgSize = ref("thumbnail");
            const imgSizes = ref([
                {label: "Thumbnail", value: "thumbnail"},
                {label: "Full size", value: "full"},
            ]);
            const excelTypes = new Set([
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "text/csv",
            ]);

            const rf = recForm(
                emit, form, project, collection,
                revision, concept, defaults, editor, template, recordLockDuration,//, svgEditor
            )

            const miniPaintRef = ref(null);

            const {draw: nuDraw, editImage: editImageMP, saveImage, saveImageLoading} = miniPaint(rf.uploadImageMeta, miniPaintRef, rf.insertImage)
            
            function miniPaintFullscreen(){
                miniPaintRef.value.contentDocument.documentElement.requestFullscreen()
            }

            const RecordTemplatesDialog = defineAsyncComponent(()=>import("./RecordTemplatesDialog"))

            function tileProps(tile){
                const ret = {};
                if(tile.type.split("/")[0] == "video"){
                    ret.draggable = true;
                    ret.onDragstart = function(evt){
                        evt.dataTransfer.setData("video", JSON.stringify(tile));
                        rf.uploaderDisabled.value = true;
                    }
                    ret.onDragend = function(){
                        rf.uploaderDisabled.value = false;
                    }
                }
                return ret;
            }

            async function renameFile(scope, f){
                try{
                    await axios.patch(rf.uploadUrl.value, {
                            file: f.id,
                            name: scope.value,
                        },
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    );
                    scope.set();
                }
                catch(e){
                    Notify.create({
                        message: e.message,
                        type: "negative"
                    });
                }
            }

            const drawDialog = ref(false);
            const ketcherRef = ref(null);

            const {loading: ketcherLoading, insertMol: _insertMol, loadMol} = ketcher(ketcherRef, rf.uploadImageMeta, rf.insertImage)

            async function editImage(rf){
                let jsd = null;
                if(rf.json_data){
                    jsd = (await axios.get(rf.json_data)).data;
                }
                if(rf.type == "image/svg+xml"){
                    if(jsd){
                        drawDialog.value = true;
                        loadMol(jsd);
                    }
                    else{
                        Notify.create({
                            type: "info",
                            message: "General SVGs cannot be edited",
                        })
                    }
                }
                else{
                    editImageMP(rf, jsd);
                }
            }

            async function insertMol(){
                await _insertMol();
                drawDialog.value = false;
            }

            const disableClose = computed(()=> rf.savingConcept.value || rf.saving.value || rf.videoLoading.value);

            function windowUnload(){
                rf.handleClose();
            }

            window.addEventListener("beforeunload", windowUnload);
            onBeforeUnmount(function(){
                window.removeEventListener("beforeunload", windowUnload);
            })

            return {
                ...rf,
                ...editorUtils(rf.recFiles, editor, rf), miniPaintFullscreen,
                imgFileValue, editorToolbar, editor, imgSizes, imgSize,
                excelTypes,
                nuDraw, miniPaintRef, editImage, saveImage, saveImageLoading, RecordTemplatesDialog,
                fileType2icon, tileProps, renameFile, drawDialog, ketcherRef, insertMol, ketcherLoading, disableClose
            }
            
        },
    }
    
</script>
<template>
    <dialog-header no-bg-class class="bg-sx-black q-pr-none" :close-button="false">
        <div class="flex justify-between">
            <div class="fw-500 q-py-sm text-sx-white fs-12 flex items-center q-pl-sm">
                <template v-if="addRecord===true">
                    <q-icon class="q-mr-sm" name="fas fa-plus-circle" color="sx-green"></q-icon>
                    New record
                </template>
                <template v-else>
                    <q-icon class="q-mr-sm" name="far fa-edit" color="warning"></q-icon>
                    Revise record
                </template>
            </div>
            
            <div class="flex grid-gap-05 q-py-xs">
                <q-btn size="sm" class="q-px-sm" v-if="lconcept" color="negative" @click="deleteConcept()">
                    <q-tooltip>Delete concept</q-tooltip>
                    <i class="fas fa-trash-alt fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Delete</span>
                </q-btn>
                <q-btn size="sm" class="q-px-sm" color="sx-dark-gray" @click="handleClose">
                    <q-tooltip>Close</q-tooltip>
                    <i class="fas fa-times-circle fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Close</span>
                </q-btn>
                <q-btn size="sm" class="q-px-sm" color="accent" @click="saveEntry()">
                    <q-tooltip>Save record</q-tooltip>
                    <i class="fas fa-check-circle fs-15"></i>
                    <span class="fs-08 gt-sm q-mx-sm">Save</span>
                </q-btn>
            </div>
        </div>
    </dialog-header>

    <form ref="formEl" class="q-pa-md">
        <q-input 
            outlined dense
            v-bind="fields.label"
            :onUpdate:modelValue="saveConcept"
            class="bg-sx-white q-mt-sm q-mb-md"/>
        
        <div class="sx-form d-grid grid-md-col-3 grid-gap-1">
            <q-editor
                :model-value="fields.text.modelValue" ref="editor"
                :onUpdate:modelValue="updateConcept(fields.text['onUpdate:modelValue'])"
                class="grid-md-col-span-2"
                :toolbar="editorToolbar" :definitions="editorDefinitions"
                toolbar-toggle-color="accent"
                @drop.native="evt => dropCapture(evt)"
            />
            <input type="hidden" :name="fields.text.name" :value="fields.text.modelValue">
            <div>
                <div class="d-grid grid-gap-05">
                    <q-uploader
                        v-model="files" ref="uploader"
                        outlined flat
                        class="full-width" label="Drag & drop files here"
                        style="border: solid #d2d2d2 1px"
                        auto-upload  multiple batch max-files="5"
                        :url="uploadUrl"
                        :form-fields="[{
                            name: 'csrfmiddlewaretoken',
                            value: csrf,
                        }]"
                        field-name="files"
                        :max-file-size="25*1024*1024"
                        @rejected="filesRejected"
                        @uploaded="filesUploaded"
                    />
                    
                    <q-file v-model="camera"
                        bg-color="sx-dark-blue"
                        label-color="white"
                        label="Use camera"
                        rounded
                        :disable="!cameraCheck"
                        :capture="'environment'"
                        :accept="'image/*'"
                        :loading="cameraLoading"
                        ref="cameraInput"
                    >
                        <template v-slot:prepend>
                          <q-icon color="white" class="q-pl-md" name="fas fa-camera" @click.stop.prevent />
                        </template>
                    </q-file>
                </div>
            </div>
        </div>

        <input type="hidden" name="file" :value="rf.id" :key="rf.id" v-for="rf in recFiles" />
        
        <div v-if="recFiles.length" class="flex grid-gap-05 q-mt-sm q-pt-sm" style="border-top: solid #D2D2D2 1px">
            <div :key="rf.id" v-for="(rf, idx) in recFiles"
                class="bg-sx-black text-sx-white flex column items-center relative-position record-file q-py-sm rounded-borders">
                
                <q-btn icon="fa fa-times-circle" size="sm" flat dense class="rm-file-button" @click="removeFile(idx)">
                    <q-tooltip>Remove file</q-tooltip>
                </q-btn>
                
                <q-btn v-if="viewable(rf)" icon="fa fa-search" size="sm" flat dense class="view-file-button" @click="viewFile = rf">
                    <q-tooltip>View file</q-tooltip>
                </q-btn>
                
                <img :onDragstart="thumbnailDragStart(rf)" :src="rf.thumbnails.small" :alt="rf.name" v-if="rf.thumbnails?.small" style="width: 90%">
                <q-icon size="2rem" :name="fileIcon(rf)" v-else />
                <div class="ellipsis q-px-sm fs-07 text-center q-mt-sm full-width">{{rf.name}}</div>
                <q-tooltip>{{rf.name}}</q-tooltip>
            </div>
        </div>

        <div v-if="lconcept" class="flex justify-between items-start q-pt-sm q-mt-sm" style="border-top: solid #d2d2d2 1px">
            <div>
                <q-badge>
                    <q-icon name="fa fa-save"></q-icon>
                    <span class="q-ml-sm">{{conceptSaveTime}}</span>
                    <q-tooltip>Concept saved {{new Date(lconcept.modified).toLocaleString()}}</q-tooltip>
                </q-badge>
            </div>
        </div>

        <q-dialog :model-value="viewFile !== null" @hide="viewFile=null" full-height full-width >
            <q-card class="overflow-hidden">
                <dialog-header>Preview of file {{viewFile.name}}</dialog-header>
                <record-file no-opts full-size v-bind="viewFile"></record-file>
            </q-card>
        </q-dialog>
    </form>
</template>

<style scoped>
    .rm-file-button{
        position: absolute;
        top: 0rem;
        right: 0rem;
        z-index: 50;
        color: var(--sx-red);
    }

    .view-file-button{
        position: absolute;
        top: 1.5rem;
        right: 0rem;
        z-index: 50;
        color: "white";
    }

    .record-file{
        border: solid #D2D2D2 1px;
        max-width: 120px;
    }
</style>

<script>
    import {ref, toRefs, watch, computed, onUnmounted} from "vue";
    import {Cookies, Notify, Dialog, debounce, date} from "quasar";
    import axios from "axios";
    import { EnhancedSet as ESet } from '@datastructures-js/set';
    import {form} from "@maddogcz/djangoforms";
    import {urls} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordFile from "./RecordFile";

    export default {
        props: ["form", "project", "collection", "revision", "concept", "addRecord"],
        emits: ["cancel", "added", "revised", "concept"],
        components: {RecordFile, DialogHeader},
        inheritAttrs: false,
        setup(props, {emit}){
            const {form: recForm, project, collection, revision, concept, addRecord} = toRefs(props);
            const lconcept = ref(concept.value);
            const {data, fieldsCfg, errors, getErrors} = form(recForm);
            const recFiles = ref([]);
            const initObj = concept.value || revision.value?.latest || {};
            if(Object.keys(initObj).length){
                for(const a of ["label", "text"]){
                    data.value[a] = initObj[a];
                }
                recFiles.value = [...initObj.files];
            }
            const formEl = ref(null);
            const uploadUrl = ref("");
            urls("notebook:upload-file").then(u=>{
                uploadUrl.value = u;
            });

            const csrf = Cookies.get("csrftoken");

            const urlName = computed(function(){
                let name = "project";
                const params = [project.value.pk];
                if(collection.value){
                    name = "collection";
                    if(collection.value.slug){
                        name = "collection-slug";
                        params.push(collection.value.slug);
                    }
                    else{
                        params.push(collection.value.pk);   
                    }
                }
                return [name, params];
            });

            async function saveEntry(concept=false){
                if(formEl.value === null){
                    return;
                }
                const fd = new FormData(formEl.value);
                if(concept){
                    let change = false;
                    for(const [k, v] of fd){
                        if((initObj[k] || '') != v){
                            if(k == "file"){
                                continue;
                            }
                            change = true;
                        }
                    }
                    if(!change){
                        const initFiles = new ESet((initObj.files || []).map(f=>f.id));
                        const currentFiels = new ESet(recFiles.value.map(f=>f.id));
                        if(initFiles.equals(currentFiels)){
                            return;
                        }
                    }
                    fd.set("concept", true);
                }
                
                let res
                if(revision.value){
                    res = (await axios.put(
                        await urls(`notebook:revision`, [revision.value.pk]), fd,
                        {
                            headers: {
                                "X-CSRFToken": csrf,
                            }
                        }
                    )).data;
                }
                else{
                    fd.set("csrfmiddlewaretoken", csrf);
                    const [name, params] = urlName.value;
                    res = (await axios.post(
                        await urls(`notebook:${name}`, params), fd
                    )).data;
                }
                if(concept){
                    emit("concept", true, revision.value || false);
                    return res;
                }
                if(res.status){
                    emit(revision.value ? "revised" : "added", res.object);
                }
                else{
                    errors.value = getErrors(res.form.errors);
                }
            }   

            let el = document.createElement('input');
            const cameraCheck = el.capture != undefined;
            el.remove();

            const files = ref([]);
            const camera = ref(null);
            const cameraLoading = ref(false);
            const cameraInput = ref(null);
            const uploader = ref(null);

            watch(camera, async function(){
                if(camera.value){
                    cameraLoading.value = true;
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", csrf);
                    fd.set("files", camera.value);
                    const res = (await axios.post(
                        uploadUrl.value,
                        fd
                    )).data;
                    recFiles.value.push(...res.files);
                    camera.value = null;
                    cameraLoading.value = false;
                    cameraInput.value.blur();
                    _saveConcept();
                }
            });

            function filesRejected(files){
                const msg = [];
                for(const f of files){
                    let m;
                    switch(f.failedPropValidation){
                        case "max-files":
                            m = "Upload maximum 5 files at a time";
                            break;
                        case "max-file-size":
                            m = "Maximum file size is 25 MB"
                            break;
                    }
                    msg.push(`<li>${f.file.name}: ${m}</li>`);
                }
                Notify.create({
                    message: `<div><b>Rejected files(s):</b><div><ul>${msg.join('')}</ul>`,
                    html: true,
                    type: "warning",
                })
            }

            function filesUploaded({xhr}){
                const data = JSON.parse(xhr.response);
                recFiles.value.push(...data.files);
                uploader.value.removeUploadedFiles();
                _saveConcept();
            }

            const type2icon = {
                "application/pdf": "far fa-file-pdf",
                "text/csv": "far fa-file-excel",
                "image/jpg": "far fa-file-image",
                "image/png": "far fa-file-image",
            }

            function fileIcon(f){
                return type2icon[f.type] || "far fa-file";
            }

            function removeFile(i){
                recFiles.value.splice(i, 1);
            }

            const conceptStatus = ref(null);

            async function _saveConcept(){
                if(formEl.value === null){
                    return;
                }
                lconcept.value = (await saveEntry(true)).concept;
                conceptTime();
                // console.log("Save concept... one day");
            }

            const saveConcept = debounce(_saveConcept, 3000);
            

            function updateConcept(update){
                return function(evt){
                    update(evt);
                    saveConcept();
                }
            }

            async function deleteConcept(){
                let name, params;
                if(revision.value){
                    name = "revision";
                    params = [revision.value.pk];
                }
                else{
                    [name, params] = urlName.value;
                }
                await axios.delete(
                    await urls(`notebook:${name}`, params),
                    {
                        headers: {
                            "X-CSRFToken": csrf,
                        },
                        data: revision.value ? {
                            revision: true
                        } : null,
                    }
                );
                Notify.create({
                    message: "Concept deleted",
                    type: "positive",
                });
                emit("concept", false, revision.value || false);
                emit('cancel');
            }

            const conceptSaveTime = ref("");

            function conceptTime(){
                if(lconcept.value){
                    const now = new Date();
                    const stime = new Date(lconcept.value.modified);
                    const rdif = now - stime;
                    let val;
                    if(rdif < 15 * 1000){
                        val = "now";
                    }
                    else if(rdif < 60 * 1000){
                        val = "< 1 minute ago";
                    }
                    else if(rdif < 60 * 60 * 1000){
                        const mval = date.getDateDiff(now, stime, "minutes");
                        val = `${mval} minute(s) ago`
                    }else{
                        val = `${date.getDateDiff(now, stime, "days")} day(s) ago`
                    }   
                    conceptSaveTime.value = val;

                }
                else{
                    conceptSaveTime.value = "";
                }
            }
            conceptTime();

            const interval = setInterval(conceptTime, 5000);
            onUnmounted(function(){
                clearInterval(interval);
            });

            function viewable(f){
                return f.type == "application/pdf" || f.type.split("/")[0] == "image";
            }

            const viewFile = ref(null);

            async function handleClose(){
                await saveEntry(true);
                emit('cancel');
            }

            const editorToolbar = [
                ['left', 'right', 'center', 'justify'],
                ['bold', 'italic', 'strike', 'underline', 'subscript', 'superscript', 'link'],
                ['undo', 'redo'],
                ['viewsource', 'fullscreen', 'resize', 'removeFormat'],
            ]

            const editor = ref(null);

            const editorDefinitions = {
                'fullscreen': {icon: "fa fa-expand"},
            }

            function thumbnailDragStart(rf){
                return function(evt){
                    evt.dataTransfer.setData("img", JSON.stringify(rf));
                }
            }

            function dropCapture(evt){
                const img = evt.dataTransfer.getData("img");
                if(img){
                    const data = JSON.parse(img);
                    evt.preventDefault();
                    evt.stopImmediatePropagation();
                    const res = editor.value.runCmd(
                        "insertHTML",
                        `<img
                            src='${evt.ctrlKey ? data.url : data.thumbnails.large}'
                            style='max-width: 100%;' alt='${data.name}'
                        />`
                    );
                }
            }

            return {
                fields: fieldsCfg(), camera, saveEntry, formEl, uploadUrl, csrf, files, cameraLoading, cameraInput,
                filesRejected, filesUploaded, uploader, recFiles, fileIcon, removeFile, updateConcept, saveConcept,
                cameraCheck, deleteConcept, lconcept, conceptSaveTime, viewable, viewFile, addRecord, handleClose,
                editorToolbar, editorDefinitions, editor, thumbnailDragStart, dropCapture
            }
        },
    }
    
</script>
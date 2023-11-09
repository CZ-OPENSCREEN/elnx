import {ref, watch, computed, onUnmounted, onMounted, nextTick, reactive} from "vue";
import {Cookies, Notify, Dialog, Loading, debounce, date} from "quasar";
import axios from "axios";
import { EnhancedSet as ESet } from '@datastructures-js/set';
import {form} from "@maddogcz/djangoforms";
import {urls, DefaultDict, hasKey} from "@screenx/core/utils";
import { Buffer } from 'buffer';
import {extractUUIDs} from "./utils";


const FILE_VALIDATION_ERRORS = {
    "max-files": "Upload maximum 5 files at a time",
    "max-file-size": "Maximum file size is 25 MB",
}


export default function(
    emit, frm, project, collection, revision,
    concept, defaults, editor, svgEditor
){
    const lconcept = ref(concept.value);
    const {data, fieldsCfg, errors, getErrors} = form(frm);
    const recFiles = ref([]);
    const savingConcept = ref(false);
    const saving = ref(false);
    const initObj = computed(function(){
        return lconcept.value || revision.value?.latest || {};
    });
    for(const a of ["label", "text"]){
        for(const o of [initObj, defaults]){
            if(o.value && o.value[a]){
                data.value[a] = o.value[a];
            }
        }
    }
    if(initObj.value?.files){
        recFiles.value = [...initObj.value?.files];
    }
    else if(defaults.value?.files){
        recFiles.value = [...defaults.value?.files];
    }
    const formEl = ref(null);
    const uploadUrl = ref("");
    urls("notebook:upload-file").then(u=>{
        uploadUrl.value = u;
    });

    async function uploadFiles(files){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", csrf);
        for(const f of files){
            fd.append("files", f);
        }
        const res = (await axios.post(
            uploadUrl.value,
            fd
        )).data.files;
        recFiles.value.push(...res);
        _saveConcept();
        return res;
    }

    const csrf = Cookies.get("csrftoken");

    const urlName = computed(function(){
        let name = "project";
        const params = [project.value.id];
        if(collection.value){
            name = "collection";
            if(collection.value.slug){
                name = "collection-slug";
                params.push(collection.value.slug);
            }
            else{
                params.push(collection.value.id);   
            }
        }
        return [name, params];
    });

    async function saveEntry(concept=false){
        if(formEl.value === null){
            return;
        }
        await nextTick(); // wait for everything to get into HTML form
        const fd = new FormData(formEl.value);
        if(concept){
            let change = false;
            for(const [k, v] of fd){
                if((initObj.value[k] || '') != v){
                    if(k == "file"){
                        continue;
                    }
                    change = true;
                }
            }
            if(!change){
                const initFiles = new ESet((initObj.value.files || []).map(f=>f.id));
                const currentFiels = new ESet(recFiles.value.map(f=>f.id));
                if(initFiles.equals(currentFiels)){
                    return;
                }
            }
            fd.set("concept", true);
        }
        
        let res
        if(!concept){
            saving.value = true;
        }
        if(revision.value){
            res = (await axios.put(
                await urls(`notebook:revision`, [revision.value.id]), fd,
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
            emit("concept", true, revision.value || false, res.collection || null);
            return res;
        }
        if(res.status){
            emit(revision.value ? "revised" : "added", res.object, res.collection, res.edited);
        }
        else{
            saving.value = false;
            if(res.form){
                errors.value = getErrors(res.form.errors);
            }
            else if(res.message){
                Notify.create({
                    message: res.message,
                    type: res.type || "negative",
                });
            }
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
            await uploadFiles([camera.value]);
            camera.value = null;
            cameraLoading.value = false;
            cameraInput.value.blur();
        }
    });

    function filesRejected(files){
        const msg = [];
        for(const f of files){
            const m = FILE_VALIDATION_ERRORS[f.failedPropValidation];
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
        const uuids = extractUUIDs(data.value.text);
        const f = recFiles.value[i];
        if(uuids.has(f.id)){
            Notify.create({
                message: "This file is apparently a part of the record body. Please don't remove it!",
                type: "warning",
            });
        }
        else{
            recFiles.value.splice(i, 1);
            _saveConcept();
        }
    }

    const conceptStatus = ref(null);

    async function _saveConcept(){
        if(formEl.value === null || saving.value){
            return;
        }
        savingConcept.value = true;
        const se = (await saveEntry(true));
        savingConcept.value = false;
        if(se && se.concept){
            lconcept.value = se.concept;
            conceptTime();
        }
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
            params = [revision.value.id];
        }
        else{
            [name, params] = urlName.value;
        }
        const res = (await axios.delete(
            await urls(`notebook:${name}`, params),
            {
                headers: {
                    "X-CSRFToken": csrf,
                },
                data: revision.value ? {
                    revision: true
                } : null,
            }
        )).data;
        Notify.create({
            message: "Concept deleted",
            type: "positive",
        });
        emit("concept", false, revision.value || false, res.collection || null);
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

    onMounted(function(){
        _saveConcept();
    });

    onUnmounted(function(){
        clearInterval(interval);
    });

    const viewabeSubtypes = new Set([
        "pdf", "vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ]);

    function viewable(f){
        const [type, subtype] = f.type.split("/");
        if(type == 'image'){
            return true;
        }
        if(type == "application"){
            return viewabeSubtypes.has(subtype);
        }
        return false;
        return f.type == "application/pdf" || f.type.split("/")[0] == "image";
    }

    const viewFile = ref(null);

    async function handleClose(){
        await saveEntry(true);
        emit('cancel');
    }

    const imgFiles = computed(function(){
        const res = [];
        for(const f of recFiles.value){
            if(f.type.split("/")[0] == "image"){
                res.push(f)
            }
        }
        return res;
    });
    
    const editorDefinitions = {
        // 'fullscreen': {icon: "fa fa-expand"},
        'insertImage': {
            icon: 'fa fa-file-image',
            tip: 'Insert image',
            handler(){fileInsertDialog.value = true},
            disable(){
                return imgFiles.value.length == 0;
            }
        },
        'editDrawing': {
            icon: "fa fa-file-edit",
            tip: "Edit drawing",
            disable({caret}){
                // if(caret.range){
                //     window.__start = caret.range.startContainer;
                // }
                // console.log(caret.range);
            }
        }
    }

    const fileInsertDialog = ref(false);

    
    const uploaderDisabled = ref(false);
    function thumbnailDragStart(rf){
        return function(evt){
            evt.dataTransfer.setData("img", JSON.stringify(rf));
            uploaderDisabled.value = true;
        }
    }

    function insertImage(file, thumbnail=true){
        const src = thumbnail ? file.thumbnails.large : file.url;
        editor.value.runCmd(
            "insertHTML",
            `<img
                src='${src}' loading="lazy"
                style='max-width: 100%;' alt='${file.name}'
            />`
        );
    }

    function dropCapture(evt){
        const img = evt.dataTransfer.getData("img");
        if(img){
            const data = JSON.parse(img);
            evt.preventDefault();
            evt.stopImmediatePropagation();
            insertImage(data, !evt.ctrlKey);
        }
        else{
            // handlePaste(evt.dataTransfer);
            handleFilesInput(evt.dataTransfer);
            evt.preventDefault();
            evt.stopImmediatePropagation();
        }
    }

    function svgTemplate(width, height, url){
        return `<svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg" xmlns:svg="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
         <g class="layer">
          <title>Layer 1</title>
          <image height="${height}" id="svg_1" width="${width}" x="0" xlink:href="${url}" y="0"/>
         </g>
        </svg>`
    }

    const draw = ref(false);
    let _svgEditor = null;
    watch(draw, function(val){
        if(!val){
            _svgEditor = null;
        }
    });

    function getSvgEditor(){
        return new Promise((resolve, reject)=>{
            if(_svgEditor){
                resolve(_svgEditor);
            }
            let c = 0;
            const i = setInterval(function(){
                if(svgEditor.value){
                    const w = svgEditor.value.contentWindow;
                    if(w.svgEditor && w.svgEditor.isReady){
                        _svgEditor = w.svgEditor;
                        clearInterval(i);
                        setTimeout(function(){
                            resolve(_svgEditor);
                        }, 200);
                        
                    }
                }
                c++
                if(c >= 20){
                    reject();
                }
            }, 200);
        });
    }
    
    async function saveDrawing(insert=false){
        const fd = new FormData();
        const svgEdit = await getSvgEditor();
        fd.set("csrfmiddlewaretoken", csrf);
        fd.set("drawing", svgEdit.svgCanvas.getSvgString())
        // if(f){
        //     fd.set("name", `annotation_${f.id}.svg`);
        // }
        const res = (await axios.post(uploadUrl.value, fd)).data;
        recFiles.value.push(...res.files);
        draw.value = false;
        if(insert){
            insertImage(res.files[0]);
        }
        await nextTick();
        _saveConcept();
    }

    async function annotateImage(img, thumbnail){
        let svg;
        if(img.type.split("/")[1] == "svg+xml"){
            svg = (await axios.get(img.url)).data;
        }
        else{

            const res = (
                await axios.get(
                    await urls("notebook:image-info", [img.id, thumbnail ? 'large' : 'full'])
                )
            ).data;
            const imgData = (await axios.get(
                thumbnail ? img.thumbnails.large : img.url,
                {
                    responseType: 'arraybuffer'
                }
            )).data

            const imgHref = `data:image/png;base64, ${new Buffer(imgData, 'binary').toString('base64')}`;
            svg = svgTemplate(
                res.width, res.height,
                imgHref,
            )
        }
        draw.value = true;
        const svgEditor = await getSvgEditor();
        svgEditor.loadFromString(svg);
    }

    async function handleFilesInput(dt, evt){
        if(dt.files.length > 5){
            Notify.create({
                message: FILE_VALIDATION_ERRORS["max-files"],
                type: "negative",
            });
            return;
        }
        for(const f of dt.files){
            if(f.size > 25 * (1024**2)){
                Notify.create({
                    message: FILE_VALIDATION_ERRORS["max-file-size"],
                    type: "negative",
                });
                return;
            }
        }
        Loading.show({
            delay: 200,
            message: "Uploading files...",
        })
        const files = await uploadFiles(dt.files);
        for(const f of files){
            if(f.type.split("/")[0] == "image"){
                insertImage(f);
            }
        }
        Loading.hide();
        // recFiles.value.push(...await uploadFiles(dt.files));
    }

    function handlePaste(evt){
        const cd = evt.clipboardData || evt.originalEvent?.clipboardData;
        if(cd && cd.files.length){
            evt.preventDefault();
            evt.stopImmediatePropagation();
            handleFilesInput(cd);
        }
        return false;
    }

    return {
        fields: fieldsCfg(), camera, saveEntry, formEl, uploadUrl, csrf, files, cameraLoading, cameraInput,
        filesRejected, filesUploaded, uploader, recFiles, fileIcon, removeFile, updateConcept, saveConcept,
        cameraCheck, deleteConcept, lconcept, conceptSaveTime, viewable, viewFile, handleClose,
        editorDefinitions, thumbnailDragStart, dropCapture, imgFiles, fileInsertDialog, insertImage,
        draw, annotateImage, saveDrawing, uploaderDisabled, handlePaste, savingConcept, saving
    }
}

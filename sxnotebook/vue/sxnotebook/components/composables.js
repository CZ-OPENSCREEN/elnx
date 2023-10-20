import {ref, watch, computed, onUnmounted} from "vue";
import {Cookies, Notify, Dialog, debounce, date} from "quasar";
import axios from "axios";
import { EnhancedSet as ESet } from '@datastructures-js/set';
import {form} from "@maddogcz/djangoforms";
import {urls} from "@screenx/core/utils";


export function recForm(
    emit, frm, project, collection, revision,
    concept, addRecord, editor
){
    const lconcept = ref(concept.value);
    const {data, fieldsCfg, errors, getErrors} = form(frm);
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
        'fullscreen': {icon: "fa fa-expand"},
        'insertImage': {
            icon: 'fa fa-file-image',
            tip: 'Insert image',
            handler(){fileInsertDialog.value = true},
            disable(){
                return imgFiles.value.length == 0;
            }
        }
    }

    const fileInsertDialog = ref(false);

    

    function thumbnailDragStart(rf){
        return function(evt){
            evt.dataTransfer.setData("img", JSON.stringify(rf));
        }
    }

    function insertImage(file, thumbnail=true){
        editor.value.runCmd(
            "insertHTML",
            `<img
                src='${thumbnail ? file.thumbnails.large : file.url}'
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
    }

    return {
        fields: fieldsCfg(), camera, saveEntry, formEl, uploadUrl, csrf, files, cameraLoading, cameraInput,
        filesRejected, filesUploaded, uploader, recFiles, fileIcon, removeFile, updateConcept, saveConcept,
        cameraCheck, deleteConcept, lconcept, conceptSaveTime, viewable, viewFile, addRecord, handleClose,
        editorDefinitions, thumbnailDragStart, dropCapture, imgFiles, fileInsertDialog, insertImage
    }
}
import {ref, watch, computed, onUnmounted, onMounted, nextTick, reactive, inject} from "vue";
import {escapeHtml} from "@vue/shared";
import {Cookies, Notify, Dialog, Loading, debounce, date} from "quasar";
import axios from "axios";
// import { EnhancedSet as ESet } from '@datastructures-js/set';
import {form} from "@maddogcz/djangoforms";
import {urls, safeHtml /*, scrollToTarget*/} from "@screenx/core/utils";
import MultiDialog from "@screenx/core/components/MultiDialog";
import {watchTask, removeTask} from "@screenx/core/utilsAsync";
import {extractUUIDs} from "../components/utils";

const FILE_VALIDATION_ERRORS = {
    "max-files": "Upload maximum 5 files at a time",
    "max-file-size": "Maximum file size is 25 MB",
}


export default function(
    emit, frm, project, collection, revision,
    concept, defaults, editor, template, lockDuration
){
    const {data, fieldsCfg, errors, getErrors} = form(frm);
    const recFiles = ref([]);
    const savingConcept = ref(false);
    const saving = ref(false);
    const initObj = computed(function(){
        return concept.value || revision.value?.latest || {};
    });
    const _lock = ref(null);
    let lockTimeout = null;
    let unlockAt = null;
    const lock = computed({
        get(){
            return _lock.value;
        },
        set(val){
            if(lockTimeout){
                clearTimeout(lockTimeout);
                lockTimeout = null;
                unlockAt = null;
            }
            if(val?.concept?.lock){
                _lock.value = val.concept.lock;
                if(val.lockTime){
                    unlockAt = (val.lockTime + lockDuration.value) * 1000;
                    lockTimeout = setTimeout(
                        function(){
                            _lock.value = null;
                            lockTimeout = null;
                            Dialog.create({
                                title: "Record lock expired",
                                message: "Lock ont this recod has expired. Do you wan to re-lock the record and continue editing?",
                                cancel: true,
                                persistent: true,
                            }).onOk(function(){
                                saveEntry(true, false, true);
                            }).onCancel(function(){
                                emit("cancel");
                            });
                        },
                        unlockAt - (new Date()).getTime(),
                    );
                }
            }
            else{
                _lock.value = null;
            }
        }
    });

    const lockInfo = ref({locked: false, toUnlock: ""});

    let lockInfoInterval = setInterval(function(){
        lockInfo.value.locked = _lock.value !== null;
        if(unlockAt){
            let lf = (unlockAt - new Date().getTime()) / 1000;
            if(lf > 60){
                lockInfo.value.toUnlock = `${parseInt(lf / 60)} m`;
            }
            else{
                lockInfo.value.toUnlock = `${parseInt(lf)} s`;
            }
        }
    }, 500);

    if(initObj.value.lock){
        const linit = {concept: {lock: initObj.value.lock}};
        if(initObj.value.lockTime){
            linit.lockTime = initObj.value.lockTime;
        }
        lock.value = linit;
    }
    // const settings = inject("settings");
    for(const a of ["label", "text", "tags", "public", "user_groups", "metadata"]){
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

    function handleLock(obj){
        if(obj.lock){
            Dialog.create({
                title: "Record locked",
                message: `This record is currently being modified by user: ${obj.lock.user}`,
            }).onOk(function(){
                emit("cancel");
            });
            return false;
        }
        return true;
    }


    // handleLock(initObj.value);

    function mergeFiles(files){
        const cfiles = new Set();
        for(const f of recFiles.value){
            cfiles.add(f.id);
        }
        recFiles.value.push(
            ...files.filter(f=>!cfiles.has(f.id))
        );
    }

    async function _uploadFiles(fd, timeout=5){
        fd.set("record", revision.value?.pk  || "");
        fd.set("concept", concept.value?.pk || "");
        try{
            let res = (await axios.post(
                uploadUrl.value,
                fd,
                {
                    timeout: timeout * 1000,
                }
            )).data;
            if(res.async){
                const taskId = res.async;
                try{
                    res = await watchTask(taskId);
                    removeTask(taskId);
                }
                catch(e){
                    res = {"errors": [e]}
                }
            }
            if(res.errors?.length){
                Notify.create({
                    message: res.errors.map(escapeHtml).join("<br>"),
                    html: true,
                    type: "warning",
                });
            }
            mergeFiles(res.files);
            saveConceptNow(true);
            return res;
        }
        catch(e){
            Notify.create({
                message: `Network error: ${e.message}`,
                type: "negative",
            });
            return false;
        }
    }

    async function uploadImageMeta(file, meta, metaFormat="json"){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", csrf);
        fd.set("image", file);
        fd.set(metaFormat, meta);
        return await _uploadFiles(fd);
    }

    async function uploadFiles(files, video=false){
        if(template.value){
            Notify.create({
                message: "Uploading files to templates is not possible",
                type: "info",
            });
            return [];
        }
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", csrf);
        for(const f of files){
            fd.append("files", f);
        }
        if(video){
            fd.set("convert", "1");
        }
        return await _uploadFiles(fd, video ? 90 : 5);
    }

    const csrf = Cookies.get("csrftoken");

    const urlName = computed(function(){
        if(template.value){
            return ["template", []];
        }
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

    function removeLbs(str){
        if(str && str.constructor === String){
            return str.replaceAll("\r\n", '').replaceAll("\n", "");
        }
        return str;
    }

    async function saveEntry(concept=false, unlock=false, allowEmpty=false){
        if(formEl.value === null){
            return;
        }
        editor.value.save();
        await nextTick(); // wait for everything to get into HTML form
        const fd = new FormData(formEl.value); // TODO: tady stačí nastavit nějaké img onerror na repro
        
        let change = false;
        if(concept){
            for(const [k, v] of fd){
                let dataVal = data.value[k];
                const field = frm.value.fields[k];
                if(field && ((field.widget == "ModelAutocomplete" && field.multiple) || field.widget == "TagWidget")){
                    const init = new Set(initObj.value[k] || []);
                    if(dataVal.length && dataVal[0].constructor === Object){
                        dataVal = dataVal.map(v=>v.value || v.name);
                    }
                    const cval = new Set(dataVal);
                    if(!init.symmetricDifference(cval).size == 0){
                        console.log(init, cval);
                        change = true;
                    }
                }
                else if(
                    removeLbs(initObj.value[k] || '') != removeLbs(dataVal)){
                    if(k == "file"){
                        continue;
                    }
                    change = true;
                }
            }
            if(!change){
                if(!lock.value && !allowEmpty){
                    emit("cancel");
                    return;
                }
                const initFiles = new Set((initObj.value.files || []).map(f=>f.id));
                const currentFiels = new Set(recFiles.value.map(f=>f.id));
                if(initFiles.symmetricDifference(currentFiels).size == 0){
                    if(unlock){
                        fd.set("noChange", 1);
                    }
                    else if(!allowEmpty){
                        return true;
                    }
                }
            }
            fd.set("concept", true);
            if(unlock){
                fd.set("unlock", 1);
            }
        }
        if(lock.value){
            fd.set("lock", lock.value);
        }

        let res
        if(!concept){
            saving.value = true;
        }
        try{

            if(revision.value){
                res = (await axios.put(
                    await urls(`notebook:revision`, [revision.value.id]), fd,
                    {
                        headers: {
                            "X-CSRFToken": csrf,
                        },
                        timeout: 5000,
                    }
                )).data;
                if(!handleLock(res)){
                    return;
                }
            }
            else{
                fd.set("csrfmiddlewaretoken", csrf);
                const [name, params] = urlName.value;
                res = (await axios.post(
                    await urls(`notebook:${name}`, params), fd, {
                        timeout: 5000,
                    }
                )).data;
                if(!handleLock(res)){
                    return;
                }
                
            }
            // recFiles.value.push(...(res.extra_files || []));
            mergeFiles(res.extra_files || []);
            if(concept){
                emit("update:concept", res.concept, revision.value || false, res.collection || null);
                lock.value = unlock ? null : res;
                return res;
            }
            if(res.status){
                emit(revision.value ? "revised" : "added", res.object, res.collection, res.project, res.edited);
                lock.value = null;
            }
            else{
                lock.value = res;
                if(res.form){
                    errors.value = getErrors(res.form.errors);
                }
                // if(res.lock){
                //     lock.value = res.lock;
                // }
                else if(res.message){
                    Notify.create({
                        message: res.message,
                        type: res.type || "negative",
                    });
                }
            }
        }
        catch(e){
            Notify.create({
                message: `Network error: ${e.message}`,
                type: "negative",
            });
            saving.value = false;
            return false;
        }
        saving.value = false;
    }   

    const el = document.createElement('input');
    const cameraCheck = el.capture != undefined;
    el.remove();
    // const cameraCheck = false;

    // const files = ref([]);
    // const camera = ref(null);
    // const cameraLoading = ref(false);
    // const cameraInput = ref(null);
    // const uploader = ref(null);

    // watch(camera, async function(){
    //     if(camera.value){
    //         cameraLoading.value = true;
    //         await uploadFiles([camera.value]);
    //         camera.value = null;
    //         cameraLoading.value = false;
    //         cameraInput.value.blur();
    //     }
    // });

    const files = ref([]);
    // const camera = ref(null);
    const cameraLoading = ref(false);
    const cameraInput = ref(null);
    const uploader = ref(null);

    async function camera(evt){
        const files = evt.target.files;
        if(files.length){
            cameraLoading.value = true;
            await uploadFiles(files);
            evt.target.value = "";
            cameraLoading.value = false;
            evt.target.blur();
        }
    }


    const videoInput = ref(null);
    const videoLoading = ref(false);
    async function videoInputChange(evt){
        const files = evt.target.files;
        if(files.length > 5){
            Notify.create({
                message: FILE_VALIDATION_ERRORS["max-files"],
                type: "negative",
            }); 
            evt.target.value = "";
            return;
        }
        if([...files].filter(f=>f.size > 1024**2 * 200).length){
            Notify.create({
                message: "Maximum file size for conversion is 200 MB",
                type: "negative",
            }); 
            evt.target.value = "";
            return;
        }
        if(files.length){
            videoLoading.value = true;
            // Loading.show({
            //     message: "Converting video files..."
            // });
            await uploadFiles(files, true);
            // Loading.hide();
            evt.target.value = "";
            videoLoading.value = false;
            evt.target.blur();
        }
    }


    function filesRejected(files){
        const msg = [];
        for(const f of files){
            const m = FILE_VALIDATION_ERRORS[f.failedPropValidation];
              msg.push(safeHtml`<li>${f.file.name}: ${m}</li>`);
        }
        Notify.create({
            message: safeHtml`<div><b>Rejected files(s):</b><div><ul>${msg.join('')}</ul>`,
            html: true,
            type: "warning",
        })
    }

    function filesUploaded({xhr}){
        const data = JSON.parse(xhr.response);
        // recFiles.value.push(...data.files);
        mergeFiles(data.files);
        uploader.value.removeUploadedFiles();
        saveConceptNow(true);
    }

    const type2icon = {
        "application/pdf": "far fa-file-pdf",
        "text/csv": "far fa-file-csv",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "far fa-file-excel",
        "image/jpg": "far fa-file-image",
        "image/png": "far fa-file-image",
    }

    // function fileIcon(f){

    //     if(f.type.split("/")[0] == "image"){
    //         return "far fa-file-image";
    //     }
    //     return type2icon[f.type] || "far fa-file";
    // }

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
            saveConceptNow();
        }
    }

    const conceptStatus = ref(null);

    async function saveConceptNow(allowEmpty=false){
        if(formEl.value === null || saving.value){
            return;
        }
        savingConcept.value = true;
        const se = (await saveEntry(true, false, allowEmpty));
        savingConcept.value = false;
    }

    const saveConcept = debounce(saveConceptNow, 3000);
    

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
        savingConcept.value = true;
        try{

            const data = {lock: lock.value};
            if(revision.value){
                data.revision = true;
            }

            const res = (await axios.delete(
                await urls(`notebook:${name}`, params),
                {
                    headers: {
                        "X-CSRFToken": csrf,
                    },
                    data,
                    timeout: 5000,
                }
            )).data;
            Notify.create({
                message: "Concept deleted",
                type: "positive",
            });
            emit("update:concept", null, revision.value || false, res.collection || null);
            emit('cancel');
            lock.value = null;
        }
        catch(e){
            Notify.create({
                message: `Network error: ${e.message}`,
                type: "negative",
            });
        }
        savingConcept.value = false;
    }

    const conceptSaveTime = ref("");

    function conceptTime(){
        if(concept.value){
            const now = new Date();
            const stime = new Date(concept.value.modified);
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
    
    watch(concept, function(){
        conceptTime();
    }, {immediate: true});

    const interval = setInterval(conceptTime, 5000);

    function editorReady(scrollTarget){
        if(scrollTarget){
            const doc = document.getElementsByClassName("tox-edit-area__iframe")[0].contentDocument;
            const tagName = scrollTarget.target.tagName.toLowerCase() == "b" ? "strong" : scrollTarget.target.tagName;
            const tags = doc.getElementsByTagName("body")[0].querySelectorAll(tagName);
            const scrollable = doc.getElementsByTagName("html")[0];
            let pxGuess = scrollTarget.pxGuess;

            let elmIdx;
            if(scrollTarget.elementIndexPath){
                let e = doc.body;
                const trc = e.getElementsByClassName("timeline-record-content");
                if(trc.length){
                    e = trc[trc.length - 1];
                }
                for(const i of scrollTarget.elementIndexPath){
                    e = e.children[i];
                    if(!e){
                        break;
                    }
                }
                if(e){
                    elmIdx = e;
                }
            }

            if(elmIdx){
                // scrollToTarget(elmIdx, scrollable);
                pxGuess = elmIdx.getBoundingClientRect().top;
            }
            else if(tags.length == scrollTarget.targetCount){
                pxGuess = tags[scrollTarget.targetIndex].getBoundingClientRect().top;
             
                /*scrollTo.scrollIntoView({
                    behavior: "smooth",
                    "block": "start",
                    "inline": "nearest"
                });*/

            }
            
            scrollable.scroll({
                top: pxGuess - 60, 
                behavior: "smooth"
            });

        }
        // saveConceptNow();
    }

    // onMounted(async function(){
    //     await nextTick();
    // });

    onUnmounted(function(){
        clearInterval(interval);
        clearInterval(lockInfoInterval);;
    });

    const viewabeCt = new Set([
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/csv",
    ]);
    const vt = new Set(["application", "text"]);

    function viewable(f){
        const [type, subtype] = f.type.split("/");
        if(type == 'image' && f.thumbnails){
            return true;
        }

        if(viewabeCt.has(f.type)){
            return true;
        }
        return false;
        // return f.type == "application/pdf" || f.type.split("/")[0] == "image";
    }

    const viewFile = ref(null);

    async function handleClose(){
        if(!saving.value || !savingConcept.value){
            if(await saveEntry(true, true)){
                emit('cancel');
            }
        }
    }

    const uploaderDisabled = ref(false);
    function thumbnailDragStart(rf){
        return function(evt){
            evt.dataTransfer.setData("img", JSON.stringify(rf));
            uploaderDisabled.value = true;
        }
    }

    function insertImage(file, thumbnail=true){
        const src = thumbnail ? file.thumbnails.large : file.thumbnails.full;
        editor.value.runCmd(
            "insertHTML",
            safeHtml`<img
                src='${src}' loading="lazy"
                style='max-width: 100%;' alt='${file.name}'
            />`
        );
    }

    function insertTwoColumns(){
         editor.value.runCmd(
            "insertHTML",
            `<table width="100%" class="multi-col-table" style="width: clamp(100%, 100%, 100%)">
                <tr>
                    <td style="vertical-align:top; width: 50%; max-width: 50%; padding: 0.5rem">&nbsp;</td>
                    <td style="vertical-align:top; width: 50%; max-width: 50%; padding: 0.5rem">&nbsp;</td>
                </tr>
            </table>`
        );
    }

    let _localDrag = false;


    async function sanitizeHTML(html, stripStyle=false){
        Loading.show({
            delay: 200,
            message: "Processing pasted HTML...",
        });
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("html", html);
        if(stripStyle){
            fd.set("stripStyle", "1");
        }

        let res;
        try{
            res = (await axios.post(
                await urls("notebook:sanitize-html"),
                fd, {timeout: 20000}
            )).data;
            if(res.warnings && res.warnings.length){
                Notify.create({
                    message: res.warnings.map(escapeHtml).join("<br>"),
                    html: true,
                    type: "warning",
                });
            }
        }
        catch(e){
            Notify.create({
                message: `Error in HTML processing: ${e.message}`,
                type: "negative",
            });
            res = {html, files: []};
        }
        Loading.hide();
        return res;
    }

    async function insertSanitizedHTML(phtml, clear=false, stripStyle=false){
        const {html, files} = await sanitizeHTML(phtml, stripStyle);
        // recFiles.value.push(...(files || []));
        mergeFiles(files || []);
        editor.value.runCmd(clear ? "mceSetContent" : "mceInsertContent", html);
        // editor.value.runCmd(
        //     "mceInsertClipboardContent", {html}
        // );
    }

    function dropCapture(evt){
        if(_localDrag){
            const idxRm = [];
            const ti = evt.dataTransfer.items
            for(let i=ti.length-1; i>=0; i--){
                const item = ti[i];
                if(item.kind == "file"){
                    evt.preventDefault();
                    evt.stopImmediatePropagation();
                    return;
                    // evt.dataTransfer.items.remove(i);
                }
            }
            return;
        }
        const img = evt.dataTransfer.getData("img");
        const video = evt.dataTransfer.getData("video");
        if(img){
            const data = JSON.parse(img);
            evt.preventDefault();
            evt.stopImmediatePropagation();
            insertImage(data, !evt.ctrlKey);
        }
        else if(video){
            const data = JSON.parse(video);
            evt.preventDefault();
            evt.stopImmediatePropagation();
            editor.value.runCmd(
                "insertHTML",
                `<video controls width="320" height="">
                    <source src="${data.url}" type="${data.type}">
                    Your browser does not support the video tag.
                </video>
                `
            );
        }
        else if(evt.dataTransfer.files.length > 0){
            handleFilesInput(evt.dataTransfer);
            evt.preventDefault();
            evt.stopImmediatePropagation();
        }
        else{
            const phtml = evt.dataTransfer.getData("text/html");
            if(phtml){
                evt.preventDefault();
                evt.stopImmediatePropagation();
                insertSanitizedHTML(phtml);
                return;

            }
        }
    }

    function dragStartCapture(evt){
        _localDrag = true;
    }

    function dragEndCapture(evt){
        _localDrag = false;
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
        if(files?.files){
            const images = [];
            let ask = false;
            for(const f of files.files){
                if(f.type.split("/")[0] == "image"){
                    images.push(f);
                    if(!ask){
                        ask = f.thumbnails.full != f.thumbnails.large;
                    }
                    // insertImage(f);
                }
            }
            if(ask){
                const d = Dialog.create({
                    title: "Image insert options",
                    message: "How do you want to insert the images?",
                    options: {
                        type: 'radio',
                        model: true,
                        items: [
                            {label: "Thumbnail (recommended)", value: true},
                            {label: "Full size", value: false},
                        ]
                    },
                    ok: {
                        class: "insert-dialog-ok",
                    },
                    cancel: true,
                    persistent: true,
                }).onOk(data=>{
                    for(const img of images){
                        insertImage(img, data);
                    }
                });
                setTimeout(function(){
                    const el = document.getElementsByClassName("insert-dialog-ok");
                    if(el.length){
                        el[0].focus();
                    }
                }, 100);

            }
            else if(images.length){
                for(const img of images){
                    insertImage(img);
                }
            }
        }
        Loading.hide();
        // recFiles.value.push(...await uploadFiles(dt.files));
    }

    function handlePaste(evt){
        const cd = evt.clipboardData || evt.originalEvent?.clipboardData;
        if(!cd){
            return;
        }
        const phtml = cd.getData("text/html");
        const fileCount = cd.files.length;
        if(!phtml && fileCount){
            evt.preventDefault();
            evt.stopImmediatePropagation();
            handleFilesInput(cd);
        }

        if(phtml){
            evt.preventDefault();
            evt.stopImmediatePropagation();
            insertSanitizedHTML(phtml);
            // const files = {
            //     files: [...cd.files],
            // }
            // const items = [
            //     {label: "HTML", value: "html"},
            //     {label: "HTML without styles", value: "html-nostyle"},
            // ]
            // if(fileCount){
            //     items.push({label: "Image", value: "image"})
            // }
            // if(items.length == 2 && settings.value.paste != "ask"){
            //     return;
            // }


            //    Dialog.create({
            //     // title: "Paste options",
            //     component: MultiDialog,
            //     componentProps: {
            //         noHeader: true,
            //         content: [
            //             {
            //                 message: "How do you want to paste this data as?",

            //             },
            //             {
            //                 type: 'options',
            //                 model: 'html',
            //                 isValid: val => val !== null,
            //                 props:{
            //                     options: items
            //                 }
            //                 // items,
            //             },
            //             {
            //                 type: "options",
            //                 optionsType: "checkbox",
            //                 // model: ,
            //                 // props: {
            //                 //     label: "Remember my choice"
            //                 // }
            //             }
            //         ]
            //     },
            //     // options: {
            //     // },
            //     // ok: {
            //     //         class: "paste-dialog-ok",
            //     //     },
            //     cancel: true,
            //     persistent: true,
            // })
            
            // Dialog.create({
            //     title: "Paste options",
            //     message: "How do you want to paste this data as?",
            //     options: {
            //         type: 'radio',
            //         model: 'html',
            //         isValid: val => val !== null,
            //         items,
            //     },
            //     ok: {
            //             class: "paste-dialog-ok",
            //         },
            //     cancel: true,
            //     persistent: true,
            // }).onOk(data=>{
            //     if(data == "html"){
            //         insertSanitizedHTML(phtml);
            //     }
            //     else if(data == "html-nostyle"){
            //         insertSanitizedHTML(phtml, false, true);
            //     }
            //     else{
            //         handleFilesInput(files);            
            //     }
            // });
            // setTimeout(function(){
            //     const el = document.getElementsByClassName("paste-dialog-ok");
            //     if(el.length){
            //         el[0].focus();
            //     }
            // }, 100);
            // return;
        }

        // if(cd && cd.files.length){
        //     if(cd.files.length == 1 && phtml){
        //     }
        //     handleFilesInput(cd);
        // }
        // const phtml = cd.getData("text/html");
        // if(phtml){
        //     evt.preventDefault();
        //     evt.stopImmediatePropagation();
        //     insertSanitizedHTML(phtml);
        // }
        // return false;
    }

    function sanitizeContent(content){
        insertSanitizedHTML(content, true);
    }

    const templateDialog = ref(false);
    // function useTemplateDialog(){

    // }

    const fields = fieldsCfg();

    function insertTemplate(template){
        editor.value.runCmd("mceInsertContent", template);
        templateDialog.value = false;
        // if(fields.text.modelValue){
        //     Dialog.create({
        //         title: "Template confirmation",
        //         message: "Using template will erase current content. Do you want to continue?",
        //         cancel: true,
        //     }).onOk(function(){
        //         editor.value.runCmd("mceSetContent", template);
        //         templateDialog.value = false;    
        //     });
        // }
        // else{
        //     editor.value.runCmd("mceSetContent", template);
        //     templateDialog.value = false;
        // }
    }

    async function pasteAs(){
        try{
            const cb = (await navigator.clipboard.read())[0];
            if(cb.types.length == 0){
                Notify.create({
                    message: "Empty clipboard",
                    type: "info",
                })
                return;
            }
            const types = new Set(cb.types);
            const ptypes = [];
            if(types.has("text/plain")){
                ptypes.push({label: "Plain text", value: "plain"});
            }
            if(types.has("text/html")){
                ptypes.push({label: "Formatted text", value: "html"});
                ptypes.push({label: "Formatted text without styles", value: "html-nostyles"});
            }
            if(types.has("image/png")){
                ptypes.push({label: "Image", value: "image"});
            }

            async function handle(val){
                if(val == "plain"){
                    const txt = await (await cb.getType("text/plain")).text();
                    editor.value.runCmd("mceInsertContent", escapeHtml(txt).replace(/\n/g, "<br />"));
                }
                else if(val.startsWith("html")){
                    insertSanitizedHTML(await (await cb.getType("text/html")).text(), false, val=="html-nostyles")
                }
                else{

                    const file = new File([await cb.getType("image/png")], "image.png");
                    handleFilesInput({files: [file]});
                }
            }

            if(ptypes.length > 1){
                Dialog.create({
                    title: "Insert content",
                    message: "How do you want to insert content?",
                    options: {
                        type: "radio",
                        model: null,
                        items: ptypes
                    },
                    isValid(v){
                        return v != null;
                    },
                    cancel: true,
                }).onOk(handle);
            }
            else{
                handle(ptypes[0].value);
            }

        }
        catch(e){
            if(e.name == "NotAllowedError"){
                Notify.create({
                    message: "For this feature to work please allow 'access to clipboard' persmission in your browser.",
                    type: "info",
                });
            }
            else{
                Notify.create({
                    message: "It seems that your browser doesn't support this feature.",
                    type: "info",
                });
            }
        }
    }

    return {
        fields, camera, saveEntry, formEl, uploadUrl, csrf, files, cameraLoading, cameraInput,
        filesRejected, filesUploaded, uploader, recFiles, /*fileIcon,*/ removeFile, updateConcept, saveConcept,
        cameraCheck, deleteConcept, conceptSaveTime, viewable, viewFile, handleClose,
        thumbnailDragStart, dropCapture, insertImage, dragStartCapture, dragEndCapture, editorReady,
        uploaderDisabled, handlePaste, savingConcept, saving, saveConceptNow, insertTwoColumns, // tags,
        sanitizeContent, /*useTemplateDialog,*/ templateDialog, insertTemplate, videoInputChange, videoInput, videoLoading,
        pasteAs, uploadImageMeta, lockInfo
    }
}

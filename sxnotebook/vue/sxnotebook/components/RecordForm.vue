<template>
    <form ref="formEl">
        <q-input 
            outlined dense
            v-bind="fields.label"
            :onUpdate:modelValue="saveConcept"
            class="bg-sx-white q-mt-sm q-mb-md"/>
        
        <div class="sx-form d-grid grid-md-col-3 grid-gap-1">
            <q-editor
                :model-value="fields.text.modelValue"
                :onUpdate:modelValue="updateConcept(fields.text['onUpdate:modelValue'])"
                class="grid-md-col-span-2"
            />
            <input type="hidden" :name="fields.text.name" :value="fields.text.modelValue">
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

        <input type="hidden" name="file" :value="rf.id" :key="rf.id" v-for="rf in recFiles" />
        
        <div class="flex grid-gap-05 q-mt-sm q-pt-sm" style="border-top: solid #D2D2D2 1px">
            <div :key="rf.id" v-for="(rf, idx) in recFiles" 
                class="bg-sx-light-black text-sx-white flex column items-center relative-position record-file q-px-md q-py-sm rounded-borders">
                <q-btn icon="fa fa-times-circle" size="sm" flat dense class="rm-file-button" @click="removeFile(idx)">
                    <q-tooltip>Remove file</q-tooltip>
                </q-btn>
                <q-icon size="2rem" :name="fileIcon(rf)" />
                <div class="ellipsis fs-08 q-mt-sm full-width">{{rf.name}}</div>
            </div>
        </div>

        <div class="flex justify-between items-start q-pt-sm q-mt-sm" style="border-top: solid #d2d2d2 1px">
            <div></div>
            <div class="flex grid-gap-05">
                <q-btn color="sx-black" icon="fas fa-times-circle" label="Cancel" @click="$emit('cancel')" />
                <q-btn color="accent" @click="saveEntry()" icon="fas fa-check-circle" label="Save" />
            </div>
        </div>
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

    .record-file{
        border: solid #D2D2D2 1px;
        max-width: 120px;
    }
</style>

<script>
    import {ref, toRefs, watch} from "vue";
    import {Cookies, Notify, debounce} from "quasar";
    import axios from "axios";
    import {form} from "@maddogcz/djangoforms";
    import {urls} from "@screenx/core/utils";

    export default {
        props: ["form", "project", "collection", "revision"],
        emits: ["cancel", "added", "revised"],
        setup(props, {emit}){
            const {form: recForm, project, collection, revision} = toRefs(props);
            const {data, fieldsCfg, errors, getErrors} = form(recForm);
            const recFiles = ref([]);
            if(revision.value){
                for(const a of ["label", "text"]){
                    data.value[a] = revision.value.latest[a];
                }
                recFiles.value = revision.value.latest.files;
            }
            const formEl = ref(null);
            const uploadUrl = ref("");
            urls("notebook:upload-file").then(u=>{
                uploadUrl.value = u;
            });

            const csrf = Cookies.get("csrftoken");

            async function saveEntry(concept=false){
                const fd = new FormData(formEl.value);
                if(concept){
                    fd.set("concept", true);
                }
                let urlName = "project";
                const params = [project.value.pk];
                if(collection.value){
                    urlName = "collection";
                    if(collection.value.slug){
                        urlName = "collection-slug";
                        params.push(collection.value.slug);
                    }
                    else{
                        params.push(collection.value.pk);   
                    }
                }
                let res
                if(revision.value){
                    res = (await axios.put(
                        await urls(`notebook:project`, [revision.value.pk]), fd,
                        {
                            headers: {
                                "X-CSRFToken": csrf,
                            }
                        }
                    )).data;
                }
                else{
                    fd.set("csrfmiddlewaretoken", csrf);
                    res = (await axios.post(
                        await urls(`notebook:${urlName}`, params), fd
                    )).data;
                }
                console.log(res);
                if(concept){
                    return res;
                }
                console.log("nig");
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
            }

            function fileIcon(f){
                return type2icon[f.type] || "far fa-file";
            }

            function removeFile(i){
                recFiles.value.splice(i, 1);
            }

            const conceptStatus = ref(null);

            async function _saveConcept(){
                // await saveEntry(true)
                console.log("Save concept... one day");
            }

            const saveConcept = debounce(_saveConcept, 3000);
            

            function updateConcept(update){
                return function(evt){
                    update(evt);
                    saveConcept();
                }
            }

            return {
                fields: fieldsCfg(), camera, saveEntry, formEl, uploadUrl, csrf, files, cameraLoading, cameraInput,
                filesRejected, filesUploaded, uploader, recFiles, fileIcon, removeFile, updateConcept, saveConcept,
                cameraCheck
            }
        },
    }
    
</script>
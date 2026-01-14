<template>
    <div class="sx-container q-pt-md">
        <div class="sx-view-title text-uppercase" style="font-size: 1.25rem;">
            <i class="fad fa-file-upload q-mr-sm"></i>
            Data import
        </div>

        <q-tabs
            :model-value="tab"
            @update:model-value="updateTab"
            align="justify"
            class="sx-tabs" 
            active-bg-color='primary' 
            indicator-color="transparent" 
            content-class="bg-sx-light-gray q-mt-sm"
            >
            <q-tab :key="i.name" v-for="i in imports" :label="i.label" :name="i.name"></q-tab>
        </q-tabs>
        <q-tab-panels v-model="tab" keep-alive>
            <q-tab-panel class="q-px-none q-py-sm" :name="name" :key="name" v-for="{name, label, ...rest} in imports">
                <div>
                    <q-toggle v-model="runAsync" label="Async" v-if="importAsync===null"></q-toggle>
                    <component
                        :is="importComponent"
                        :uploader-cfg="getUploaderCfg(name)"
                        :submit="submit(name)"
                        @set-files="setFiles(name, $event)"
                        v-bind="rest"
                        :submitting="submitting"
                    >
                        <template #results>
                            <div class="q-mt-md">
                                <template v-if="results[name]">
                                    <div class="flex justify-end q-mb-md" v-if="asyncRes">
                                        <q-btn label="Clean results" icon="fa fa-trash" color="primary" @click="cleanAsyncRes"></q-btn>
                                    </div>
                                    <template v-if="results[name].errors && results[name].errors.length">
                                        <q-toolbar class="bg-negative text-white shadow-2">
                                            <q-toolbar-title>Errors</q-toolbar-title>
                                        </q-toolbar>

                                        <q-list dense>
                                            <q-item :key="midx" v-for="(m, midx) in results[name].errors">
                                                <q-item-section>
                                                    {{m}}
                                                </q-item-section>
                                            </q-item>
                                        </q-list>
                                    </template>
                                    
                                    <q-card style="border: solid 2px var(--q-primary);" v-if="results[name].messages && results[name].messages.length">
                                        <q-toolbar class="bg-positive text-white shadow-2">
                                            <q-toolbar-title>Messages</q-toolbar-title>
                                        </q-toolbar>

                                        <q-list class="q-pa-sm" bordered separator>
                                            <q-item :key="midx" v-for="(m, midx) in results[name].messages">
                                                <q-item-section>
                                                    {{m}}
                                                </q-item-section>
                                            </q-item>
                                        </q-list>
                                    </q-card>

                                    <q-card style="border: solid 2px var(--q-primary);" v-if="results[name].files">
                                        <div :key="idx" v-for="(f, idx) in results[name].files">
                                            <q-toolbar class="bg-primary text-white">
                                                <q-toolbar-title>Report: {{f.filename}}</q-toolbar-title>
                                            </q-toolbar>
                                            <q-list class="q-pa-sm" bordered separator>
                                                <q-item :key="midx" v-for="(m, midx) in f.messages">
                                                    <q-item-section>
                                                        {{m}}
                                                    </q-item-section>
                                                </q-item>
                                            </q-list>
                                        </div>
                                    </q-card>

                                </template>
                                <q-card style="border: solid 2px;" v-if="details">
                                    <q-toolbar
                                        :class="{
                                            'bg-negative': details.type == 'error',
                                            'bg-warning': details.type == 'warning',
                                            'bg-positive': details.type == 'positive',
                                            'text-white': details.type == 'error',
                                            'text-black': details.type == 'warning',
                                            'text-white': details.type == 'positive',
                                        }"
                                    >
                                        <q-toolbar-title>{{details.type == 'errors' ? 'Errors' : 'details'}}: {{details.filename}}</q-toolbar-title>
                                        <q-btn flat dense icon="fa fa-times" @click="details=null;"></q-btn>
                                    </q-toolbar>
                                    <q-list class="q-pa-sm" bordered separator>
                                        <q-item :key="idx" v-for="(e, idx) in details.messages">
                                            <q-item-section>
                                                {{e}}
                                            </q-item-section>
                                        </q-item>
                                    </q-list>
                                </q-card>
                            </div>
                        </template>
                    </component>
                    
                </div>
            </q-tab-panel>
        </q-tab-panels>
    </div>

</template>

<script>
    import qs from "qs";
    import axios from "axios";
    import {ref, toRefs, computed, defineAsyncComponent, reactive, watch} from "vue";
    import {escapeHtml} from "@vue/shared";
    import {Cookies, Notify} from "quasar";
    import {deepFreeze, hasKey} from "@screenx/core/utils";

    import {urls, keySort} from "@screenx/core/utils";
    import {watchTask} from "@screenx/core/utilsAsync";

    export default {
        props: ["uploadFiles", "imports", "importAsync"],
        setup(props){
            const {imports, uploadFiles, importAsync} = toRefs(props);
            const url = ref("");
            urls("import").then(u=>{
                url.value = u;
            });
            const runAsync = ref(importAsync.value === null ? true : importAsync.value);

            const importMap = new Map();
            for(const i of imports.value){
                importMap.set(i.name, i);
            }

            const importComponents = {};

            const tab = ref(null);
            const files = ref([]);
            const importComponent = computed(function(){
                const tval = tab.value;
                if(!hasKey(importComponents, tval)){
                    const i = importMap.get(tval);
                    importComponents[tval] = defineAsyncComponent(async function(){
                        return await (await import(`@screenx/${i.app}/config/imports`)).default[i.component];
                    })
                }
                return importComponents[tval];
            });

            const aborters = new Set();

            async function watchAsync(fobj, type){
                try{
                    const ac = new AbortController();
                    aborters.add(ac);
                    const res = await watchTask(fobj.__meta.async, null, ac.signal);
                    aborters.delete(ac);

                    if(res.status){
                        fobj.__status = "uploaded";
                        fobj.__progressLabel = "100.00%";
                        fobj.__meta.check = deepFreeze(res["result"]);
                    }
                    else{
                        fobj.__status = "failed";
                        if(res.errors){
                            fobj.__errors = res.errors;
                        }
                    }
                }
                catch(e){
                    if(e.aborted){
                        return;
                    }
                    fobj.__status = "failed";
                }
                fobj.__progress = 1;
                if(files.value){
                    files.value = [...files.value];
                }
            }

            let fileCounter = 0;

            function file2object(f, type){
                const fobj = new File([""], f.filename, f.props);
                if(f.meta){
                    fobj.__meta = f.meta;
                    fobj.__key = `${fobj.name}-${++fileCounter}`;
                }
                if(fobj?.__meta?.async && !fobj?.__meta?.check){
                    fobj.__progress = 0.99;
                    fobj.__status = "uploading";
                    fobj.__uploaded = 1;
                    watchAsync(fobj, type);
                }
                else{
                    fobj.__progress = 1;
                    fobj.__status = "uploaded";
                    fobj.__progressLabel = "100.00%";
                    fobj.__uploaded = 1;
                }
                return fobj;
            }

            const details = ref(null);
            const results = ref({});

            function setFiles(name, files){
                files.value = files;
            }

            async function filesRemoved(fls, type){
                const removed = new Set();
                for(const f of fls){
                    const resp = await axios.delete(url.value, {
                        data: JSON.stringify({
                            fileName: f.name,
                            importType: tab.value,
                        }),
                        headers: {
                            "X-CSRFToken": Cookies.get("csrftoken"),
                        }

                    });
                    if(resp.data.status){
                        removed.add(f.__key);
                    }
                }
                if(removed.size){
                    files.value = files.value.filter(x=>!removed.has(x.__key));
                }
            }

            function filesFailed(files, xhr){
                const resp = JSON.parse(xhr.response);
                if(resp.errors){
                    files[0].__errors = resp.errors;
                }
            }

            function filesUploaded(files, xhr, type){
                const resp = JSON.parse(xhr.response);
                const f = files[0];
                if(resp.async){
                    f.__progress = 0.99;
                    f.__status = "uploading";
                    f.__meta = {async: resp.async};
                    watchAsync(f, type);
                }
                else{
                    f.__meta = {check: deepFreeze(resp)};
                }
            }

            const submitting = ref(false);

            function _getUploaderCfg(type){
                return {

                    multiple: true,
                    autoUpload: true,
                    url: computed(()=>url.value),
                    formFields: computed(()=>[
                        {
                            name: "csrfmiddlewaretoken",
                            value: Cookies.get("csrftoken"),
                        },
                        {
                            name: "importType",
                            value: type,
                        },
                        {
                            name: "async",
                            value: runAsync.value ? "1" : "0",
                        }
                    ]),
                    readonly: computed(()=>submitting.value),
                    fieldName: "file",
                    onAdded(fls){
                        // if(!hasKey(files.value, type)){
                        //     files.value[type] = [];
                        // }
                        files.value.push(...fls);
                    },
                    onRemoved(files){
                        filesRemoved(files, type);
                    },
                    onFailed: ({files, xhr})=>{
                        filesFailed(files, xhr, type);
                    },
                    onUploaded: ({files, xhr})=>{
                        filesUploaded(files, xhr, type);
                    },
                    "onUpdate:modelValue": (val)=>{
                        files.value = val;
                    },
                    modelValue: computed(function(){
                        return files.value;
                    }),
                    onShowDetails: (val)=>{
                        details.value = val;
                    }
                }
            }


            const uploaderCfg = reactive({});

            function getUploaderCfg(name){
                if(!hasKey(uploaderCfg, name)){
                    uploaderCfg[name] = _getUploaderCfg(name);
                }
                return uploaderCfg[name];
            }

            async function importData(type){
                return (await axios(url.value, {
                    params: {
                        type,
                    }
                })).data;
            }

            async function updateFiles(type, fls=null){
                if(fls === null){
                    fls = (await importData(type)).files;
                }
                files.value = fls.map(f=>file2object(f));
            }

            async function watchResult(taskId, type){
                const ab = new AbortController();
                aborters.add(ab);
                let res
                try{
                    res = await watchTask(taskId, null, ab.signal);
                }
                catch(e){
                    res = e;
                }
                aborters.delete(ab);
                if(!res.aborted){

                    const files = res.imported;
                    if(files){
                        files.sort(keySort(f=>f.filename));
                    }
                    results.value[type] = {
                        files,
                        messages: res.messages,
                        errors: res.errors,
                    };
                    // files.value = res.files.map(f=>file2object(f));
                }
                updateFiles(type);
                submitting.value = false;
            }


            function submit(importType){
                return async (params)=>{
                    const errs = [];
                    const ufiles = [];
                    for(const f of files.value){
                        if(f.__status == "uploading"){
                            errs.push(`File ${f.name} is still being uploaded`);
                        }
                        else if(f.__status == "uploaded"){
                            ufiles.push(f);
                        }
                    }
                    if(ufiles.length == 0){
                        errs.push("No files to upload");
                    }
                    if(errs.length){
                        Notify.create({
                            message: errs.map(escapeHtml).join("<br>"),
                            type: "info",
                            html: true,
                        });
                        return;
                    }
                    try{
                        submitting.value = true;
                        const data = (await axios.post(
                            url.value, 
                            qs.stringify({
                                csrfmiddlewaretoken: Cookies.get("csrftoken"),
                                params: JSON.stringify(params),
                                importType,
                                async: runAsync.value ? "1" : "0",
                                "import": "1",
                            }),
                        )).data;
                        if(data.async){
                            watchResult(data.async, importType);
                            return
                        }
                        else{
                            if(data.imported){
                                const files = data.imported;
                                files.sort(keySort(f=>f.filename));
                                results.value[importType] = {
                                    files,
                                    messages: data.messages,
                                    errors: data.errors,
                                }
                            }
                            if(data.files){
                                updateFiles(importType, data.files[importType]);
                            }
                            submitting.value = false;
                        }

                        return data;
                    }
                    catch(e){
                        Notify.create({
                            message: "Error",
                            type: "negative",
                        });
                        return {};
                    }
                }
            }

            // else if(data.files){
            //                 for(const it of Object.keys(data.files)){
            //                     const itFIles = data.files[it];
            //                     itFIles.sort(keySort(f.filename));
            //                     results.value[it] = {
                                    
            //                     }
            //                 }
            //                 // const files = data.files;

            const asyncRes = ref(null);

            async function updateTab(val){
                // const res = (await axios(url.value, {
                //     params: {
                //         type: val
                //     }
                // })).data;
                const res = await importData(val);
                for(const ab of aborters){
                    ab.abort();
                }
                aborters.clear();
                files.value = res.files.map(f=>file2object(f));
                tab.value = val;
                submitting.value = false;
                if(res.meta.importing){
                    submitting.value = true;
                }
                if(res.meta.async){
                    asyncRes.value = res.meta.async;
                    watchResult(res.meta.async, val);
                }
            }

            async function cleanAsyncRes(){
                await axios.delete(url.value, {
                    data: JSON.stringify({
                        asyncResult: asyncRes.value,
                        importType: tab.value,
                    }),
                    headers: {
                        "X-CSRFToken": Cookies.get("csrftoken"),
                    }

                });

                results.value[tab.value] = null;


            }

            updateTab(imports.value[0].name);

            return {
                url, importComponent, tab, submit, runAsync, asyncRes, submitting,
                files, results, details, getUploaderCfg, updateTab, cleanAsyncRes
            }
        },
    }


    
</script>

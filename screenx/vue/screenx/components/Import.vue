<template>
    <div class="sx-container q-pt-md">
        <div class="sx-view-title text-uppercase" style="font-size: 1.25rem;">
            <i class="fad fa-file-upload q-mr-sm"></i>
            Data import
        </div>

        <q-tabs v-model="tab" 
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
                <div class="">
                    <component
                        :is="importComponent"
                        :uploader-cfg="getUploaderCfg(name)"
                        :submit="submit(name)"
                        @set-files="setFiles(name, $event)"
                        v-bind="rest"
                    >
                        <template #results>
                            
                            <div class="q-mt-md">
                                <template v-if="results[name]">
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
    import {ref, toRefs, computed, defineAsyncComponent, reactive} from "vue";
    import {hasKey} from "@screenx/core/utils";

    import {urls/*, getSettings*/} from "@screenx/core/utils";

    export default {
        props: ["uploadFiles", "imports"],
        setup(props){
            const {imports, uploadFiles} = toRefs(props);
            const url = ref("");
            urls("import").then(u=>{
                url.value = u;
            });

            const importMap = new Map();
            for(const i of imports.value){
                importMap.set(i.name, i);
            }

            const importComponents = {};

            // const settings = getSettings();
            // const icfg = new settings.imports();
            // const importComponents = {};
            // const importComponents = [];
            // for(const i of imports.value){
            //     // const component = icfg.getImport(i.component);
            //     if(component){
            //         importComponents.push({
            //             ...i, component
            //         });
            //     }
            // }

            const tab = ref(imports.value[0].name);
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


            return {
                url, importComponent, tab,
                files: ref(uploadFiles.value), results: ref({}), details: ref(null),
            }
        },
        methods: {
            getUploaderCfg(type){
                return {
                    multiple: true,
                    url: this.url,
                    formFields: [
                        {
                            name: "csrfmiddlewaretoken",
                            value: this.$q.cookies.get("csrftoken"),
                        },
                        {
                            name: "importType",
                            value: type,
                        }
                    ],
                    fieldName: "file",
                    onRemoved: this.filesRemoved,
                    onFailed: ({files, xhr})=>{
                        this.filesFailed(files, xhr, type);
                    },
                    onUploaded: ({files, xhr})=>{
                        this.filesUploaded(files, xhr, type);
                    },
                    "onUpdate:modelValue": (val)=>{
                        this.files[type] = val;
                    },
                    modelValue: this.files[type] || [],
                    onShowDetails: (details)=>{
                        this.details = details;
                    }
                }
            },
            setFiles(name, files){
                this.files[name] = files;
            },
            filesFailed(files, xhr){
                const resp = JSON.parse(xhr.response);
                if(resp.errors){
                    files[0].__errors = resp.errors;
                }
            },
            filesUploaded(files, xhr){
                const resp = JSON.parse(xhr.response);
                files[0].__meta = {check: resp};
            },
            filesRemoved(files){
                for(const f of files){
                    axios.delete(this.url, {
                        data: JSON.stringify({
                            fileName: f.name,
                            importType: this.tab,
                        }),
                        headers: {
                            "X-CSRFToken": this.$q.cookies.get("csrftoken"),
                        }

                    });
                }
            },
            submit(importType){
                return async (params)=>{
                    try{
                        const data = (await axios.post(
                            this.url, 
                            qs.stringify({
                                csrfmiddlewaretoken: this.$q.cookies.get("csrftoken"),
                                params: JSON.stringify(params),
                                importType,
                                import: 1,
                            }),
                        )).data;
                        if(data.imported){
                            this.results[importType] = {
                                files: data.imported,
                                messages: data.messages,
                                errors: data.errors,
                            };
                        }

                        return data;
                    }
                    catch(e){
                        this.$q.notify({
                            message: "Error",
                            type: "negative",
                        });
                        return {};
                    }
                }
            }
        },
    }


    
</script>
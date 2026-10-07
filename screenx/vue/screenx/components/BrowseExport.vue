<template>
    <div>
        <form :action="cfg.urls.export" ref="exportForm" method="POST" @submit="submit" v-if="cfg.exports">
            <input type="hidden" name="csrfmiddlewaretoken" :value="$q.cookies.get('csrftoken')">
            <input type="hidden" name="format" :value="format">
            <input type="hidden" name="ids" :value="exportIdsVal">
            <input type="hidden" name="downloadToken" :value="token">
            <slot name="form"></slot>
            <q-btn-dropdown
                size="md"
                :color="color" :text-color="textColor" split
                icon="fa fa-download" @click="exportSubmit(cfg.exports[0])"
                :disable-main-btn="noIds" :disable-dropdown="noIds" :loading="loading"
            >
                <q-list>
                    <template :key="e.name" v-for="e in cfg.exports">
                        <slot name="format" :export-object="e" :run-export="()=>{exportSubmit(e)}">
                            <q-item v-if="e.component" @click="uiExport=e" clickable
                                :disable="(e.min !== null && exportIds.length < e.min) || (e.max !== null && exportIds.length > e.max)"
                            >
                                <q-item-section>
                                    {{e.label}}
                                </q-item-section>
                            </q-item>
                            <q-item v-else :disable="Array.isArray(ids) && ids.length == 0" clickable v-close-popup @click="exportSubmit(e)">
                                <q-item-section>{{e.label}}</q-item-section>
                            </q-item>
                        </slot>
                    </template>
                    <slot name="formatsAdd"></slot>
                </q-list>
            </q-btn-dropdown>
            <q-tooltip>Export</q-tooltip>
        </form>
        <q-dialog :model-value="uiExport !== null" @hide="uiExport=null" v-bind="componentDialogProps[uiExport?.name]?.dialog || {}">
            <q-card v-bind="componentDialogProps[uiExport?.name]?.card">
                <dialog-header>
                    {{uiExport.label}}
                </dialog-header>
                <q-card-section>
                    <component :is="exportComponents[uiExport.name]" :ids="exportIds" :cfg="cfg" />
                </q-card-section>
            </q-card>
        </q-dialog>
        <q-dialog :modelValue="check!==null" persistent>
            <q-card>
                <q-card-section>
                    <span v-if="!check.streaming">
                        Be careful when exporting more than 50.000 records in unstreamable format. Are you sure you want to continue?
                    </span>
                    <span v-else>
                        Are you sure you want to export more than 200.000 records?
                    </span>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn flat label="Cancel" color="primary" @click="check=null;"></q-btn>
                    <q-btn flat color="primary" @click="exportRecords(check.name);check=null;">
                        Yes, export {{ exportIds.length }} records
                    </q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<script>
    import {ref, defineAsyncComponent, toRefs, computed} from "vue";
    import {Cookies} from "quasar";
    import {v4 as uuid} from "uuid";
    import axios from "axios";
    import {processGlobImport} from "../utils.js";
    import {asyncTasks} from "../utilsAsync.js";
    import DialogHeader from "./DialogHeader.vue";

    const exportModules = processGlobImport(/\/packages\/(\w+)\/export\/(\w+)\.vue/, import.meta.glob("/packages/*/export/*.vue"));
    export default {
        props: {
            cfg: Object,
            ids: [Array, Function],
            color: {
                type: String,
                default: "primary"
            },
            textColor: {
                type: String,
                default: "white",
            }
        },
        components: {DialogHeader},
        setup(props){
            const {cfg, ids} = toRefs(props);
            const {add: addAsyncTask} = asyncTasks();
            const uiExportDialog = ref(false);
            const exportComponents = {};
            const uiExport = ref(null);
            const componentDialogProps = ref({});
            for(const e of cfg.value.exports){
                if(e.component){
                    (function(e){
                        const {module: cm, name} = e.component;
                        exportComponents[e.name] = defineAsyncComponent(
                            async function(){
                                // const component = await import(/* @vite-ignore */`@screenx/${cm}/export/${name}`);
                                const component = await exportModules[cm][name]();
                                if(component.props){
                                    componentDialogProps.value[e.name] = component.props || {};
                                }
                                return component;

                            },
                        )
                    })(e);
                }
            }

            const exportIds = computed(function(){
                if(typeof(ids.value) == 'function'){
                    return ids.value();
                }
                return [...ids.value];
            });

            return {
                exportForm: ref(null), addAsyncTask, exportIds,
                uiExportDialog, exportComponents, uiExport, componentDialogProps
            }
        },
        data(){
            return {
                format: "",
                check: null,
                // exportIds: [],
                exportIdsVal: "",
                token: "",
                loading: false,
            }
        },
        methods: {
            exportSubmit(exp){
                if(this.exportIds.length == 0){
                    this.$q.notify({
                        message: "Nothing to export",
                        type: "info",
                    })
                    return;
                }

                if(this.exportIds.length > 200000 || (this.exportIds.length > 50000 && !exp.streaming)){
                    this.check = exp;
                }
                else{
                    this.exportRecords(exp.name, exp.streaming, exp.async);
                }
            },
            checkFinish(){
                const cookie = this.$q.cookies.get("downloadFinished");
                if(cookie == this.token){
                    this.loading = false;
                }
                else{
                    setTimeout(this.checkFinish, 500);
                }
            },
            async exportRecords(format, streaming, expAsync=false){
                if(expAsync){
                    const fd = new FormData(this.exportForm);
                    fd.delete("downloadToken");
                    fd.set("ids", this.exportIds.join(","));
                    fd.set("format", format)
                    const {async: taskId, name} = (await axios.post(this.cfg.urls.export, fd)).data;
                    this.addAsyncTask(taskId, name);
                    return;
                }
                this.format = format;
                this.exportIdsVal = this.exportIds.join(",");
                if(!streaming){
                    this.token = uuid();
                    this.loading = true;
                }
                await this.$nextTick();
                if(!streaming){
                    this.checkFinish();
                }
                this.exportForm.submit();
            },
        },
        computed: {
            noIds(){
                if(this.ids.constructor === Array && this.ids.length == 0){
                    return true;
                }
                return false;
            }
        }

    }
</script>

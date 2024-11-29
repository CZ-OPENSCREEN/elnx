<template>
    <div>
        <form :action="cfg.urls.export" ref="exportForm" method="POST" @submit="submit" v-if="cfg.exports">
            <input type="hidden" name="csrfmiddlewaretoken" :value="$q.cookies.get('csrftoken')">
            <input type="hidden" name="format" :value="format">
            <input type="hidden" name="ids" :value="exportIdsVal">
            <input type="hidden" name="downloadToken" :value="token">
            <q-btn-dropdown
                color="primary" split
                icon="fa fa-download" @click="exportSubmit(cfg.exports[0])"
                :disable-main-btn="noIds" :disable-dropdown="noIds" :loading="loading"
            >
                <q-list>
                    <template :key="e.name" v-for="e in cfg.exports">
                        <slot name="format" :export-object="e" :run-export="()=>{exportSubmit(e)}">
                            <q-item :disable="Array.isArray(ids) && ids.length == 0" clickable v-close-popup @click="exportSubmit(e)">
                                <q-item-section>{{e.label}}</q-item-section>
                            </q-item>
                        </slot>
                    </template>
                    <slot name="formatsAdd"></slot>
                </q-list>
            </q-btn-dropdown>
            <q-tooltip>Export</q-tooltip>
        </form>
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
    import {ref} from "vue";
    import {Cookies} from "quasar";
    import {v4 as uuid} from "uuid";
    import axios from "axios";
    import {asyncTasks} from "@screenx/core/utilsAsync";

    export default {
        props: ["cfg", "ids"],
        setup(){
            const {add: addAsyncTask} = asyncTasks();
            return {
                exportForm: ref(null), addAsyncTask
            }
        },
        data(){
            return {
                format: "",
                check: null,
                exportIds: [],
                exportIdsVal: "",
                token: "",
                loading: false,
            }
        },
        methods: {
            exportSubmit(exp){
                if(typeof(this.ids) == 'function'){
                    this.exportIds = this.ids();
                }
                else{
                    this.exportIds = [...this.ids];
                }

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
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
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
<template>
    <div>
        <q-btn @click="get" icon="sym_o_save" v-bind="$attrs"></q-btn>
        <slot></slot>
        <q-dialog :model-value="items !== null" @hide="items=null" position="top">
            <q-card style="min-width: 500px;">
                <dialog-header>
                    <slot name="dialogHeader">User data</slot>
                </dialog-header>
                <q-card-section>
                    <slot name="prepend" :hide="()=>items=null"></slot>
                    <q-input label="Save as new" v-model="newName" @keydown.enter="save(newName)">
                        <template #prepend>
                            <q-icon name="sym_o_save"></q-icon>
                        </template>
                        <template #append>
                            <q-btn flat label="Save" @click="save(newName)" :loading="saveLoading"></q-btn>
                        </template>
                    </q-input>
                    <slot name="append"></slot>
                    <q-list>
                        <q-item v-for="(i, idx) in items" :key="i">
                            <q-item-section>
                                <span class="cursor-pointer">
                                    {{i.name}}
                                    <q-tooltip>Rename</q-tooltip>
                                </span>
                                <q-popup-edit v-model="items[idx]" v-slot="scope">
                                    <q-input
                                        v-model="scope.value.name" autofocus label="Edit name"
                                        @keyup.enter="rename(i.name, scope.value.name);scope.cancel();"
                                    ></q-input>
                                </q-popup-edit>
                            </q-item-section>
                            <q-item-section side>
                                <div>
                                    <q-btn @click="overwrite(i)" flat color="primary" icon="sym_o_edit_square" :loading="i.overwrite">
                                        <q-tooltip>Overwrite</q-tooltip>
                                    </q-btn>
                                    <q-btn @click="load(i)" flat color="primary" icon="sym_o_download" :loading="i.load">
                                        <q-tooltip>Load</q-tooltip>
                                    </q-btn>
                                    <q-btn @click="del(i)" flat color="primary" icon="sym_o_delete">
                                        <q-tooltip>Delete</q-tooltip>
                                    </q-btn>
                                </div>
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<script>
    import axios from "axios";

    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import {BigRequest, urls} from "@screenx/core/utils.js";

    export default {
        components: {
            DialogHeader,
        },
        props: {
            type: {
                type: String,
                required: true,
            },
            getData: {
                type: Function,
                default(){
                    return {};
                }
            },
            loadData: {
                type: Function,
                default(){
                    return ()=>{"nada"};
                }
            },
            loadCheck: {
                type: Function,
                default(){
                    return true;
                }
            },
            bigrequest: {
                type: Boolean,
                default: false
            },
            arraysLimit: {
                type: Object,
            },
            retries: {
                type: Number,
                default: 5,
            },
            retryDelay: {
                type: Number,
                default: 500,
            }
        },
        data(){
            return {
                items: null,
                saveLoading: false,
                newName: "",
            }
        },
        methods: {
            async get(){
                try{
                    const res = (await axios.get(await urls("userdata"), {
                        params: {
                            type: this.type,
                        }
                    })).data;
                    const items = [];
                    for(const i of res.items){
                        items.push({
                            name: i,
                            overwrite: false,
                            load: false
                        });
                    }
                    this.items = items;
                }
                catch(e){
                    this.err(e);
                }
            },
            overwrite(item){
                this.$q.dialog({
                    message: "Do you really want to overwrite this saved data?",
                    cancel: true,
                }).onOk(async ()=>{
                    item.overwrite = true;
                    await this.save(item.name, true);
                    item.overwrite = false;
                });
            },
            async save(name, overwrite=false){
                if(!overwrite){
                    this.saveLoading = true;
                }
                try{
                    const fd = new FormData();
                    const csrf = this.$q.cookies.get("csrftoken"), data = await this.getData();
                    if(this.bigrequest){
                        const br = new BigRequest();
                        if(this.arraysLimit){
                            br.arraysLimit = this.arraysLimit
                        }
                        await br.send(
                            data,
                            {name, type: this.type, rewrite: overwrite ? 1 : 0},
                            this.retries, this.retryDelay
                        );
                    }
                    else{
                        fd.set("csrfmiddlewaretoken", csrf);
                        fd.set("type", this.type);
                        fd.set("name", name);
                        fd.set("data", JSON.stringify(data));
                        const cfg = {};
                        let method = "post";
                        if(overwrite){
                            method = "put";
                            cfg["headers"] = {
                                "X-CSRFToken": csrf,
                            }
                        }
                        await axios[method](await urls("userdata"), fd, cfg);
                    }
                    this.newName = "";
                    // this.get();
                    this.msg("Data saved");
                    this.items = null;
                }
                catch(e){
                    this.err(e);
                }
                if(!overwrite){
                    this.saveLoading = false;
                }
            },
            async del(item){
                this.$q.dialog({
                    message: "Do you really want to delete this saved data?",
                    cancel: true,
                }).onOk(async ()=>{
                    await axios.delete(await urls("userdata"), {
                        headers: {
                            "X-CSRFToken": this.$q.cookies.get("csrftoken"),
                        },
                        params: {
                            name: item.name,
                            type: this.type
                        }
                    });
                    this.get();
                    this.msg("Data deleted");
                });
            },
            load(item){
                if(!this.loadCheck()){
                    this.$q.dialog({
                        message: "Do you really want to load this saved data?",
                        cancel: true,
                    }).onOk(()=>{
                        item.load = true;
                        this._load(item.name);
                        item.load = false;
                    });
                }
                else{
                    item.load = true;
                    this._load(item.name);
                    item.load = false;
                }
            },
            async _load(name){
                try{
                    let data;
                    if(this.bigrequest){
                        data = await new BigRequest().receive({name, type: this.type});
                    }
                    else{

                        const res = await axios.get(await urls("userdata"), {
                            params: {
                                type: this.type,
                                name,
                            }
                        });
                        data = res.data;
                    }
                    if(await this.loadData(data)){
                        this.items = null;
                    }
                }
                catch(e){
                    this.err(e);
                }
            },
            async rename(oldName, newName){
                try{
                    await axios.patch(
                        await urls("userdata"),
                        {
                            oldName,
                            newName,
                            type: this.type,
                        },
                        {headers: {
                                "X-CSRFToken": this.$q.cookies.get("csrftoken"),
                            }
                        }
                    );
                    this.get();
                    this.msg("Data renamed");
                }
                catch(e){
                    this.err(e);
                }
            },
            msg(m){
                this.$q.notify({
                    message: m,
                    type: "positive",
                });
            },
            err(e){
                // all handled errors should be of type HTTP 400 or text
                let msg;
                if(e.isAxiosError && e.response.status == 400){
                    msg = e.response.data;
                }
                else if(e.constructor === String){
                    msg = e;
                }
                if(msg){
                    this.$q.notify({
                        message: msg,
                        type: "negative",
                    });
                }
                else{
                    throw e;
                }
            }
        }
    }
</script>
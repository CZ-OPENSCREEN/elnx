<template>
    <div>
        <slot name="button">
            <q-btn @click="dialog=true" icon="fa fa-paperclip" label="Attachments" color="primary">
                <q-badge color="accent" floating>{{attachments.length}}</q-badge>
            </q-btn>
        </slot>
        <q-dialog v-model="dialog">
            <q-card>
                <dialog-header>Manage attachments</dialog-header>
                <q-card-section>
                    <form ref="htmlForm">
                        <q-btn icon="fa fa-plus" flat round>
                            <input
                                name="file"
                                ref="fileInput" type="file"
                                class="q-uploader__input overflow-hidden absolute-full"
                                @change="fileChange" multiple
                            >
                            <q-tooltip>Add new attachment files</q-tooltip>
                        </q-btn>
                    </form>
                    <q-list>
                        <q-item v-for="a in attachments" :key="a.pk">
                            <q-item-section avatar>
                                <q-icon name="far fa-file"></q-icon>
                            </q-item-section
>                            <q-item-section>
                                <q-item-label>
                                    {{a.type || '[EMPTY]'}}
                                    <q-popup-edit v-model="a.type" v-slot="scope">
                                        <q-input
                                            v-model="scope.value" dense autofocus label="Edit file type" class="edit-input"
                                            @keyup.enter="edit(a, 'type', scope.value); scope.cancel()"></q-input>
                                    </q-popup-edit>
                                    <q-tooltip>Edit file type</q-tooltip>
                                </q-item-label>
                                <q-item-label caption>
                                    {{a.filename}}
                                    <q-popup-edit v-model="a.filename" v-slot="scope">
                                        <q-input
                                            v-model="scope.value" dense autofocus label="Edit file name" class="edit-input"
                                            @keyup.enter="edit(a, 'filename', scope.value); scope.cancel()"></q-input>
                                    </q-popup-edit>
                                    <q-tooltip>Edit file name</q-tooltip>
                                </q-item-label>
                            </q-item-section>
                            <q-item-section side>
                                <div>
                                    <q-btn icon="fa fa-download" type="a" :href="attachmentUrl.replace('0000', a.pk)" size="sm" flat round>
                                        <q-tooltip>Download</q-tooltip>
                                    </q-btn>
                                    <q-btn @click="del(a)" flat round size="sm" icon="fa fa-trash">
                                        <q-tooltip>Delete attachment file</q-tooltip>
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

<style scoped>
    .edit-input{
        min-width: 250px;
    }
</style>

<script>
    import DialogHeader from "./DialogHeader";
    import axios from "axios";
    import {ref} from "vue";
    import {Dialog} from "quasar";
    import {urls} from "@screenx/core/utils";

    export default {
        components: {
            DialogHeader
        },
        props: ["model", "pk"],
        setup(){
            const attachmentUrl = ref("");
            urls("get-attachment", ["0000"]).then(u=>{
                attachmentUrl.value = u;
            })
            return {
                fileInput: ref(null),
                htmlForm: ref(null),
                attachmentUrl,
            }
        },
        data(){
            return {
                attachments: [],
                dialog: false,
                file: [],
            }
        },
        methods: {
            async getAttachments(){
                const res = await axios.get(await urls("attachments"), {
                    params: {
                        model: this.model,
                        pk: this.pk,
                    }
                });

                this.attachments = res.data.results;
            },
            async edit(att, field, value){
                if(att[field] != value){
                    try{
                        await axios.patch(await urls("attachments"), {
                            [field]: value,
                            attachment: att.pk,
                        }, {
                            headers: {
                                "X-CSRFToken": this.$q.cookies.get("csrftoken"),
                            }
                        });
                        this.getAttachments();
                    }
                    catch(e){
                        this.$q.notify({
                            message: e.response.data,
                            type: "negative",
                        });
                    }
                }
            },
            del(att){
                this.$q.dialog({
                    message: "Do you really want to delete this attachment?",
                    cancel: true,
                }).onOk(async ()=>{
                    await axios.delete(await urls("attachments"), {
                        data: {
                            attachment: att.pk,
                        },
                        headers: {
                            "X-CSRFToken": this.$q.cookies.get("csrftoken"),
                        },
                    });
                    this.getAttachments();
                });

            },
            async fileChange(){
                if(this.fileInput.files){
                    const fd = new FormData(this.htmlForm);
                    fd.set("csrfmiddlewaretoken", this.$q.cookies.get("csrftoken"));
                    fd.set("model", this.model);
                    fd.set("pk", this.pk);
                    try{
                        await axios.post(await urls("attachments"), fd);
                        this.getAttachments();
                    }
                    catch(e){
                        this.$q.notify({
                            message: e.response.data,
                            type: "negative",
                        });
                    }
                    this.fileInput.value = "";
                }
            }
        },
        mounted(){
            window.vue = this;
            this.getAttachments();
        }

    }
    
</script>
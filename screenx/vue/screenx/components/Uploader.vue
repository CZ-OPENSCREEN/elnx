<template>
    <q-uploader
        hide-upload-btn
        :model-value="modelValue"
        @update:model-value="$emit('update:modelValue', $event)"
        :readonly="readonly"
    >
        <!-- @removed="removed" -->
        <!-- @added="added" -->
        <template #header="scope">
            <div class="row no-wrap items-center q-py-xs q-pl-md q-pr-sm">
                <q-btn :disable="readonly" v-if="modelValue.length > 0" icon="fa fa-trash" @click="removeFiles(scope)" round dense flat >
                    <q-tooltip>Remove Uploaded Files</q-tooltip>
                </q-btn>
                <div class="col">
                    <div class="q-uploader__title">Upload your files</div>
                </div>
                <q-btn :disable="!scope.canAddFiles || readonly" type="a" icon="fa fa-plus-circle" color="accent" size="md" round dense flat>
                    <q-uploader-add-trigger />
                    <q-tooltip>Pick Files</q-tooltip>
                </q-btn>
            </div>
        </template>

        <template #list="scope">
            <q-list separator v-if="modelValue.length">

              <q-item v-for="file in modelValue" :key="file.name">
                <q-item-section side v-if="file.__status == 'failed'">
                    <q-btn
                        dense flat @click="$emit('showDetails', {type: 'error', messages: file.__errors, filename: file.name})"
                        icon="fa fa-exclamation-triangle" color="negative"
                    ></q-btn>
                    <q-tooltip>
                        <div :key="idx" v-for="(e, idx) in errorList(file.__errors)">
                            {{e}}
                        </div>
                    </q-tooltip>
                </q-item-section>
                <q-item-section side v-if="file.__status == 'uploaded'">
                    <q-btn
                        v-bind="detailBtn(file)" dense flat
                        @click="$emit('showDetails', uploadedDetails(file))"
                    >
                        <q-tooltip v-if="messages(file).length">
                            <div :key="idx" v-for="(m, idx) in messages(file)">
                                {{m}}
                            </div>
                        </q-tooltip>
                    </q-btn>
                    <!-- <q-icon v-bind="uploadedIcon(file)"></q-icon> -->
                </q-item-section>

                <q-item-section>
                  <q-item-label class="full-width filename">
                    {{ file.name }}
                  </q-item-label>
                </q-item-section>

                <q-item-section top side>
                    <q-btn
                        v-if="file.__status == 'uploaded' || file.__status == 'failed'"
                        :disable="readonly"
                        class="gt-xs"
                        size="12px"
                        flat
                        dense
                        round
                        icon="fa fa-trash"
                        @click="scope.removeFile(file)"
                    />
                    <q-circular-progress
                        v-if="file.__status == 'uploading'"
                        :max="1"
                        size="30px"
                        color="accent"
                        :value="file.__progress"
                        :indeterminate="file.__progress >= 0.99"
                    ></q-circular-progress>
                </q-item-section>
              </q-item>

            </q-list>

            <div class="text-bold q-pa-sm" v-else>No files selected...</div>
      </template>

    </q-uploader>
</template>

<style scoped>
    .filename{
        word-break: break-all;
    }
</style>

<script>
    import axios from "axios";
    import {urls} from "@screenx/core/utils.js";

    export default {
        props: ["modelValue", "readonly"],
        emits: ["update:modelValue", "showDetails"],
        data(){
            return {
                autoUpload: true,
                // fileList: [],
                sync: false, // syncing with modelValue change, skip further modelValue updates 
            }
        },
        methods: {
            uploadedIcon(file){
                let check, imp;
                const meta = file.__meta;
                if(meta){
                    check = meta.check;
                    imp = meta.import;
                }

                if(imp && imp.errors && imp.errors.length){
                    return {
                        name: "fa fa-times",
                        color: "negative",
                    }
                }

                if(check && check.warnings && check.warnings.length){
                    return {
                        name: "fa fa-exclamation-triangle",
                        color: "warning",
                    }
                }
                else{
                    return {
                        name: "fa fa-check",
                        color: "positive",
                    }
                }
            },
            messages(file, all=false){
                const res = [];
                const meta = file.__meta;
                if(meta){
                    if(meta.import && meta.import.errors){
                        for(const e of meta.import.errors || []){
                            res.push(`ERROR: ${e}`);
                        }
                    }
                    if(meta.check){
                        const check = meta.check;
                        let i = 0;
                        const len = check.warnings?.length;
                        for(const w of check.warnings || []){
                            res.push(`Warning: ${w}`);
                            if(!all && i >= 9){
                                break;
                            }
                            i++;
                        }
                        if(!all && len > 10){
                            res.push(`(${len - 10} more warning(s)...)`)
                        }
                        res.push(...(check.messages || []));
                    }
                }
                return res;
            },
            uploadedDetails(file){
                const messages = this.messages(file, true);
                let type = "positive";
                const meta = file.__meta;
                if(meta.check && meta.check.warnings){
                    type = "warning";
                }
                if(meta.import && meta.import.errors){
                    type = "error";
                }
                return {
                    messages, filename: file.name, type
                }
            },
            detailBtn(file){
                const ui = this.uploadedIcon(file);
                return {
                    icon: ui.name,
                    color: ui.color
                };
            },

            async setFiles(data){
                this.autoUpload = false;
                // this.sync = true;
                await this.$nextTick();
                const uploader = this.$refs.uploader;
                uploader.reset();
                const files = [];
                for(const f of data){
                    let file;
                    if(f.constructor !== File){
                        file = new File([""], f.filename, f.props);
                    }
                    else{
                        file = f;
                    }
                    if(f.meta){
                        file.__meta = f.meta;
                    }

                    if(file.__meta.async){
                        file.__progress = 0.99;
                        file.__status = "uploading";
                        this.watchAsync(file);
                    }
                    else{
                        file.__progress = 1;
                        file.__status = "uploaded";
                        file.__progressLabel = "100.00%";
                    }
                    files.push(file);
                }
                // uploader.addFiles(files);
                // let idx = 0;
                // for(const f of files){
                //     idx ++;
                // }
                // this.fileList = files;
                console.log(files);
                this.$emit("update:modelValue", files);
                this.autoUpload = true;
                // this.sync = false;
                await this.$nextTick();
            },
            removeFiles(scope){
                for(const f of this.modelValue){
                    scope.removeFile(f);
                }
            },
            errorList(errs){
                if(errs?.length > 15){
                    const ret = errs.slice(0, 10);
                    ret.push(`...ERROR LIST TRUNCATED, TOTAL ${errs.length} ERRORS`);
                    return ret;
                }
                return errs;
            }
        },
    }
</script>

<template>
    <div class="wrapper full-height" :class="cursorClass">
        <img v-if="ftype=='img'" loading="lazy" :src="tnUrl" :alt="name" class="img" :style="style" @click="imgw=!imgw" />
        <embed v-else-if="ftype=='pdf'" :src="tnUrl" type="application/pdf" class="pdf" :style="style" />
        <div v-else>
            <a :href="tnUrl">{{name}}</a> <q-btn v-if="isExcel" icon="fa fa-search" @click="excelView=true"></q-btn>
        </div>
        <div class="opts q-gutter-sm" v-if="!noOpts">
            <q-btn v-if="ftype == 'img'" color="primary" icon="fa fa-download" type="a" :href="url">
                <q-tooltip>Download file</q-tooltip>
            </q-btn>
            <q-btn v-if="ftype == 'img' || ftype == 'pdf'" color="primary" icon="fa fa-expand-alt" @click="fs=true">
                <q-tooltip>Full screen</q-tooltip>
            </q-btn>
        </div>
        <q-dialog v-model="fs" full-width full-height>
            <q-card>
                <dialog-header>View file {{name}}</dialog-header>
                <q-card-section class="wrapper-card-section">
                    <record-file :name="name" :type="type" :url="url" full-size no-opts></record-file>
                </q-card-section>
            </q-card>
        </q-dialog>

        <q-dialog v-model="excelView" full-width full-height>
            <q-card>
                <dialog-header>View file {{name}}</dialog-header>
                <q-card-section>
                    <excel-view :fileId="id"></excel-view>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<style scoped>
    .wrapper{
        position: relative;
    }

    .opts{
        position: absolute;
        top: 0.5rem;
        right: 0.5rem;
        visibility: hidden;
    }

    .wrapper:hover .opts{
        visibility: visible;
    }

    .wrapper-card-section{
        height: calc(100% - 50px);
    }

    .cursor-zoom-in{
        cursor: zoom-in;
    }

    .cursor-zoom-out{
        cursor: zoom-out;
    }

</style>

<script>
    import {ref, toRefs, computed} from "vue";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import ExcelView from "./ExcelView";

    export default {
        props: {
            name: String,
            type: String,
            url: String,
            id: String,
            fullSize: {
                type: Boolean,
                default: false
            },
            noOpts: {
                type: Boolean,
                default: false
            },
            thumbnail: String,
            thumbnails: Object,
        },
        name: "RecordFile",
        inheritAttrs: false,
        components: {DialogHeader, ExcelView},
        setup(props){
            const {type, fullSize, thumbnail, thumbnails, url} = toRefs(props);
            const ftype = ref("other");
            if(type.value == "application/pdf"){
                ftype.value = "pdf";
            }
            else if(type.value.split("/")[0] == "image"){
                ftype.value = "img"
            }

            const imgw = ref(true);

            const style = computed(function(){
                if(fullSize.value){
                    const ret = {};
                    if(imgw.value){
                        ret.width = "100%";
                    }
                    if(ftype.value == "pdf"){
                        ret.height = "100%";
                    }
                    return ret;
                }
                if(ftype.value == "pdf"){
                    return {
                        width: "100%",
                        height: "500px",
                    }
                }
                // else if(ftype.value == "img"){
                //     return {
                //         width: "50%",
                //     }
                // }
            });

            const tnUrl = computed(function(){
                if(thumbnail.value && thumbnails.value){
                    const res = thumbnails.value[thumbnail.value];
                    if(res){
                        return res;
                    }
                }
                return url.value;
            });

            const fs = ref(false);

            const cursorClass = computed(function(){
                if(fullSize.value && ftype.value == "img"){
                    return `cursor-zoom-${imgw.value ? 'in' : 'out'}`;
                }
                return "";
            });

            const excelView = ref(false);
            const isExcel = computed(function(){
                return type.value == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
            });

            return {
                ftype, style, fs, imgw, tnUrl, cursorClass, excelView, isExcel
            }
        }
    }
</script>
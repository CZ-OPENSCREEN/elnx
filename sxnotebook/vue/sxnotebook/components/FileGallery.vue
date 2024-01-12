<template>
    <div class="q-mt-md" style="border: solid var(--sx-dark-gray) 2px;">
        <div class="q-py-sm q-px-md fw-500 fs-09 bg-sx-light-gray flex justify-between items-center">
            <div class="flex items-center">
                <i class="far q-mr-sm" :class="icon"></i>
                {{label}}
            </div>
            <div class="flex grid-gap-025" v-if="activeThumbnails">
                <q-btn v-for="it in activeThumbnails" 
                    size="sm"
                    color="primary"
                    :icon="'fas ' + it.icon"
                    :class="{'gt-sm': it.val == 'full'}"
                    @click="lthumbnail=it.val" 
                    :disable="lthumbnail== it.val">
                    <q-tooltip>{{ it.label }}</q-tooltip>
                </q-btn>
            </div>
        </div>
    
        <div class="d-grid items-center grid-gap-1 q-pa-md" :class="[lthumbnail, bodyClass]" style="border-top: solid var(--sx-gray) 1px">
            <record-file :thumbnail="lthumbnail" v-bind="f" :key="f.id" v-for="f in files"></record-file>
        </div>
    </div>
</template>

<script>
    import {computed, toRefs, ref} from "vue";
    import RecordFile from "./RecordFile";

    export default {
        components: {RecordFile},
        props: {
            files: Array,
            thumbnails: {
                default: true,
            },
            thumbnail: String,
            label: String,
            icon: String,
            bodyClass: String,
        },
        setup(props){
            const {thumbnails, thumbnail} = toRefs(props);
            const allThumbnails = [
                {val: "small", label: "Small", icon: "fa-th"},
                {val: "large", label: "Larger", icon: "fa-th-large"},
                {val: "full", label: "Full", icon: "fa-square"},
            ];


            const activeThumbnails = computed(function(){
                if(!thumbnails.value){
                    return null;
                }
                const res = [];
                for(const t of allThumbnails){
                    if(thumbnails.value === true || thumbnails.value.includes(t.val)){
                        res.push(t);
                    }
                }
                return res;
            });
            const lthumbnail = ref(thumbnail.value || (activeThumbnails.value ? activeThumbnails.value[0].val : null));

            return {
                activeThumbnails, lthumbnail
            }
        }
    }
</script>
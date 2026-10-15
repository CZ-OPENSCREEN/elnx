<template>
    <div class="bg-sx-white q-pa-sm">
        <div class="q-pb-sm q-px-sm fw-600 fs-1 flex justify-between items-center">
            <div class="flex items-center">
                <q-icon class="q-mr-sm" :name="icon" />
                {{label}}
            </div>
            <div class="flex grid-gap-025" v-if="activeThumbnails">
                <q-btn v-for="it in activeThumbnails" 
                    size="sm"
                    color="primary"
                    :icon="it.icon"
                    :class="{'gt-sm': it.val == 'full'}"
                    @click="lthumbnail=it.val" 
                    :disable="lthumbnail== it.val">
                    <q-tooltip>{{ it.label }}</q-tooltip>
                </q-btn>
            </div>
        </div>
    
        <div class="d-grid items-center q-py-sm" :class="[lthumbnail, bodyClass]" style="border-top: solid var(--sx-gray) 1px">
            <record-file :thumbnail="lthumbnail" v-bind="f" :key="f.id" v-for="f in files" :img-files="imgFiles"></record-file>
        </div>
    </div>
</template>

<script>
    import {computed, toRefs, ref} from "vue";
    import RecordFile from "./RecordFile.vue";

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
            imgFiles: Array,
        },
        setup(props){
            const {thumbnails, thumbnail} = toRefs(props);
            const allThumbnails = [
                {val: "small", label: "Small", icon: "sym_o_grid_on"},
                {val: "large", label: "Larger", icon: "sym_o_grid_view"},
                {val: "full", label: "Full", icon: "sym_o_check_box_outline_blank"},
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
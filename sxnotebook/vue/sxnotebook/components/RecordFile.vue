<template>
    <div class="wrapper">
        <img v-if="ftype=='img'" :src="url" :alt="name" class="img" :style="style" />
        <embed v-else-if="ftype=='pdf'" :src="url" type="application/pdf" class="pdf" :style="style" />
        <div v-else>
            <a :href="url">{{name}}</a>
        </div>
        <div class="opts" v-if="!noOpts">
            <q-btn flat color="white" icon="fa fa-download" type="a" :href="url">
                <q-tooltip>Download file</q-tooltip>
            </q-btn>
        </div>
    </div>
</template>

<style scoped>
    .wrapper{
        position: relative;
        display: inline-block;
    }

    .opts{
        position: absolute;
        top: 0;
        right: 0;
        visibility: hidden;
    }

    .wrapper:hover .opts{
        visibility: visible;
    }

</style>

<script>
    import {ref, toRefs, computed} from "vue";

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
        inheritAttrs: false,
        setup(props){
            const {type, fullSize, thumbnail, thumbnails, url} = toRefs(props);
            const ftype = ref("other");
            if(type.value == "application/pdf"){
                ftype.value = "pdf";
            }
            else if(type.value.split("/")[0] == "image"){
                ftype.value = "img"
            }

            const style = computed(function(){
                if(fullSize.value){
                    const ret = {width: "100%"};
                    if(ftype.value == "pdf"){
                        ret.height = "99%";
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
                if(thumbnail.value){
                    const res = thumbnails.value[thumbnail.value];
                    if(res){
                        return res;
                    }
                }
                return url.value;
            });

            return {
                ftype, style
            }
        }
    }
</script>
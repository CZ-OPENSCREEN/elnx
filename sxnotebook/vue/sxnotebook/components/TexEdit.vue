<template>
    <q-card>
        <slot name="header"></slot>
        <q-card-section>
            <q-input label="TeX code" v-model="input" @update:model-value="input2src"></q-input>
        </q-card-section>
        <q-card-section>
            <img :src="texSrc" v-if="texSrc !== null">
        </q-card-section>
        <q-card-actions align=right>
            <q-btn label="Insert" color="primary" @click="insert"></q-btn>
        </q-card-actions>
    </q-card>
</template>

<script>
    import {ref} from "vue";
    import {debounce} from "quasar";
    import {urls} from "@screenx/core/utils";

    export default {
        emits: ["insertTex"],
        setup(props, {emit}){
            const input = ref("");
            const texSrc = ref(null);

            async function input2src(){
                if(input.value){
                    return (await urls("notebook:render-tex", ["0000"])).replace("0000", btoa(input.value))
                }
                return null;
            }

            async function insert(){
                emit('insertTex', await input2src());

            }

            return {
                input, texSrc, insert,
                input2src: debounce(async function(){
                    texSrc.value = await input2src();
                }, 500)
            };
        }
    }
</script>
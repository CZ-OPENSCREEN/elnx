<template>
    <form @submit.prevent="send">
        <q-input
            autofocus dense :label="addLabel" v-model="text" type="textarea" @keydown.enter="submitCheck"
            autogrow ref="input" class="input"
            @update:model-value="$emit('val', $event)"
        >
            <template #append>
                <q-btn flat round size="sm" icon="fa fa-times" @click="$emit('cancel')" v-if="reply || edit"></q-btn>
                <q-btn v-if="text.trim()" size="sm" flat round icon="fa fa-paper-plane" @click="send">
                    <q-tooltip>Send</q-tooltip>
                </q-btn>
            </template>
        </q-input>
    </form>
</template>

<style scoped>
    .input{
        min-width: 200px;
    }
</style>

<script>
    import {Cookies} from "quasar";
    import {ref, computed, toRefs, watch, useTemplateRef} from "vue";
    import axios from "axios";

    import {urls} from "@screenx/core/utils.js";

    export default {
        props: ["record", "reply", "edit"],
        emits: ["cancel", "sent", "val"],
        setup(props, {emit}){
            const text = ref("");
            emit("val", text.value);
            const {reply, record, edit} = toRefs(props);
            const input = useTemplateRef("input");

            watch([edit, reply], function(){
                if(edit.value){
                    text.value = edit.value.text;
                }
                else{
                    text.value = "";
                }
                if(input.value){
                    input.value.focus();
                }
            }, {immediate: true});

            async function send(){
                const val = text.value.trim();
                if(!val){
                    return;
                }
                let res;
                if(edit.value){
                    res = (await axios.put(
                        await urls("notebook:comment-rec", [edit.value.id]),
                        {
                            "text": val,
                        },
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    )).data.comment;
                }
                else{
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("text", val);
                    if(reply.value){
                        fd.set("parent", reply.value.id);
                    }
                    res = (await axios.post(
                        await urls("notebook:comment-rec", [record.value.pk]),
                        fd,
                    )).data.comment;
                }
                text.value = "";
                emit("sent", res);

            }

            function submitCheck(evt){
                if(evt.ctrlKey){
                    send();
                }
            }

            const addLabel = computed(function(){
                if(reply.value){
                    let rv = reply.value.text;
                    if(rv.length > 20){
                        rv = `${rv.substring(15)}...`
                    }
                    return `Reply to comment: ${rv}`
                }
                else if(edit.value){
                    return "Edit coment";
                }
                else{
                    return "Add comment";
                }
            });

            return {
                text, submitCheck, addLabel, send
            }
        }

    }
</script>

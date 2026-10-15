<template>
    <record-comment-input :record="record" @sent="processResponse" @val="newCommentVal=$event" />
    
    <div class="comments-tree q-py-xs q-px-sm">
        <q-inner-loading :showing="comments === null"></q-inner-loading>
        <q-tree
            @update:expanded="updateExpanded" :expanded="expanded" icon="none"
            no-connectors node-key="id" v-if="comments && comments.length" :nodes="comments"
            class="fs-07"
        >
            <template #default-body="prop">
                <div class="q-pa-sm q-pb-xs">
                    <div class="text-dark" style="font-size: 0.9rem !important">{{prop.node.text}}</div>
                    
                    <div class="flex grid-gap-025 q-mt-sm text-primary">
                        <q-btn :color="prop.node === reply ? 'accent' : null" dense flat size="sm" icon="sym_o_reply"
                            @click="reply=prop.node; editComment=null;"
                        >
                            <q-tooltip>Reply to this comment</q-tooltip>
                        </q-btn>
                        <q-btn
                            dense flat size="sm" v-if="user.pk == prop.node.user.id"
                            icon="sym_o_edit_square" @click="editComment=prop.node; reply=null;"
                            :color="prop.node === editComment ? 'accent' : null"
                        >
                            <q-tooltip>Edit comment</q-tooltip>
                        </q-btn>
                        <q-btn
                            v-if="prop.node.replies > 0" dense flat size="sm" icon="sym_o_forum"
                            @click="getReplies(prop.node)" :label="prop.node.replies"
                        >
                            <q-tooltip>See replies</q-tooltip>
                        </q-btn>
                        <record-comment-input
                            v-if="reply===prop.node || editComment===prop.node" :reply="reply" @cancel="reply=null; editComment=null;"
                            @sent="processResponse" :record="record" :edit="editComment"
                        />
                    </div>
                </div>
            </template>
        </q-tree>
    </div>
</template>

<style>
    .comments-tree .q-tree__node-header{
        padding-left: 0.1rem !important;
        margin-top: 0.5rem;
    }

    .comments-tree .q-tree__arrow{
        display: none !important;
    }

    .comments-tree .q-tree__node-header-content{
        color: #666;
        font-style: italic;
    }

    .comments-tree .q-tree__node--parent > .q-tree__node-collapsible > .q-tree__node-body{
        padding-left: 0px !important;
    }

    .comments-tree .q-tree__node{
        padding-left: 0px !important;
    }

    .comments-tree .q-tree__node-body{
/*        white-space: pre;*/
        word-break: break-all;
        padding: 0rem;
        background-color: #f5f5f5;
        border-top: dashed #d2d2d2 1px;
    }
</style>

<script>
    import {ref, computed, toRefs, inject, watch} from "vue";
    import {Cookies} from "quasar";
    import axios from "axios";

    import {urls} from "@screenx/core/utils.js";

    import RecordCommentInput from "./RecordCommentInput.vue";

    export default {
        props: ["record"],
        emits: ["refresh", "persistent"],
        components: {RecordCommentInput},
        setup(props, {emit}){
            const {record} = toRefs(props);
            const comments = ref(null);
            const editComment = ref(null);

            function processComment(comment){
                return {
                    id: comment.id,
                    text: comment.text,
                    user: comment.user,
                    label: `${comment.user.fullname} ${(new Date(comment.created)).toLocaleString()}`,
                    replies: comment.replies,
                    children: [],
                }   
            }

            async function getComments(parent=null){
                const params = {};
                if(parent){
                    params.parent = parent;
                }
                const res = [];

                const cs = (await axios.get(
                    await urls("notebook:comment-rec", [record.value.pk]),
                    {
                        params,
                    }
                )).data.comments;
                for(const comment of cs){
                    res.push(processComment(comment));
                }
                return res;
            }

            (async function(){
                comments.value = await getComments();
            }())

            const reply = ref(null);

            async function getReplies(comment){
                comment.children = await getComments(comment.id)
                expanded.value.push(comment.id);
                // console.log(await getComments(comment.id));
            }

            const expanded = ref([]);
            function updateExpanded(){}

            function processResponse(comment){
                if(reply.value){
                    reply.value.children.push(processComment(comment));
                    reply.value.replies++;
                    if(!expanded.value.includes(reply.value.id)){
                        expanded.value.push(reply.value.id);
                    }
                }
                else if(editComment.value){
                    editComment.value.text = comment.text;
                }
                else{
                    comments.value.push(processComment(comment));
                }
                reply.value = null;
                editComment.value = null;
                emit("refresh");
            }

            const user = inject("user");

            let persistency = false;
            emit("persistent", false);

            const newCommentVal = ref("");

            watch([newCommentVal, editComment], function(){
                let val;
                if(newCommentVal.value == '' && editComment.value === null){
                    val = false;
                }
                else{
                    val = true;
                }
                if(val !== persistency){
                    persistency = val;
                    emit("persistent", val);
                }
            })

            return {
                comments, reply, getReplies, editComment, newCommentVal,
                expanded, updateExpanded, processResponse, user,
            }

        }
    }
</script>
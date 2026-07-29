<template>
    <span>
        <q-btn @click="dialog=true" v-bind="$attrs" fab color="accent" v-show="taskList.length">
            <q-spinner v-if="running"></q-spinner>
            <q-icon v-else name="fa fa-file-export"></q-icon>
            <q-tooltip style="white-space: nowrap;">Exported files</q-tooltip>
        </q-btn>
        <q-dialog position="bottom" v-model="dialog">
            <q-card>
                <dialog-header>
                    Exported files
                    <template v-if="taskList.some(s => s.status && !s.url)">
                        <!-- ELN import also uses this. It's marginal -->
                        / Asynchronous tasks
                    </template>
                    <template #right>
                        <q-btn flat icon="fa fa-trash" v-if="!running && taskList.length > 1" @click="removeAll">
                            <q-tooltip>Remove all</q-tooltip>
                        </q-btn>
                    </template>
                </dialog-header>
                <q-card-section class="q-py-xs">
                    <q-toggle v-model="autoDownload" label="Auto-download" dense left-icon />
                </q-card-section>
                <q-card-section>
                    <q-card-section>
                        <q-list>
                            <q-item v-for="task in taskList" :class="{'bg-orange-1': task.url && task.new}">
                                <q-item-section>
                                    <q-item-label>{{task.name}}</q-item-label>
                                    <q-item-label style="font-size: .8em" caption v-if="task.date">
                                        {{relativeTime(task.date)}}
                                        <q-tooltip>{{task.date.toLocaleString('sv')}}</q-tooltip>
                                    </q-item-label>
                                </q-item-section>
                                <q-item-section avatar>
                                    <div>
                                        <q-spinner v-if="task.running"></q-spinner>
                                        <template v-else>
                                            <span v-if="task.status !== null">
                                                <q-icon
                                                    :name="`fa fa-${task.status ? 'check' : 'times'}`"
                                                    :color="task.status ? 'positive' : 'negative'" size="sm"
                                                />
                                                <q-tooltip v-if="task.messages" v-html="task.messages.map(escapeHtml).join('<br>')" />
                                            </span>
                                            <q-btn flat type="a" icon="fa fa-download" color="accent" :href="task.url" download v-if="task.url"
                                                   @click="markDownloaded(task.taskId)">
                                                <q-tooltip>Download file</q-tooltip>
                                            </q-btn>
                                            <q-btn flat @click="remove(task.taskId)" icon="fa fa-trash">
                                                <q-tooltip>Remove task</q-tooltip>
                                            </q-btn>
                                        </template>
                                    </div>
                                </q-item-section>
                            </q-item>
                        </q-list>
                    </q-card-section>
                </q-card-section>
            </q-card>
        </q-dialog>
    </span>
</template>

<script>
    import {watch} from "vue";
    import {escapeHtml} from "@vue/shared";
    import {asyncTasks} from "../utilsAsync.js";
    import {useRelativeTime} from "../composables/relativeTime.js";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";

    export default {
        components: {DialogHeader},
        setup(){
            const {running, add, taskList, remove, dialog, autoDownload, markDownloaded} = asyncTasks();
            const {relativeTime} = useRelativeTime();

            watch(taskList, (val)=>{
                if(val.length == 0){
                    dialog.value = false;
                }
            })

            function removeAll(){
                for(const tid of taskList.value.map(t=>t.taskId)){
                    remove(tid);
                }
            }

            return {
                taskList, dialog, running, remove, removeAll, autoDownload, markDownloaded, escapeHtml, relativeTime
            }
        }
    }
</script>

<template>
    <div v-if="!viewOnly" class="entry-buttons flex items-center grid-gap-025">
        <q-btn color="sx-black" icon="far fa-history" v-if="record.versions > 1" class="q-pl-sm q-pr-xs">
            <div class="sx-count bg-sx-white text-sx-black q-ml-sm q-py-xs lh-15">
                {{record.versions}}
            </div>
            <q-tooltip>Show history</q-tooltip>
            <q-menu @show="getVersions" @hide="versions=[]">
                <q-list>
                    <q-item>
                        <q-item-section>Previous record versions</q-item-section>
                    </q-item>
                    <q-item v-for="(v, index) in versions" clickable @click="getVersion(v.id)">
                        <q-item-section>#{{index + 1}}</q-item-section>
                        <q-item-section side>{{new Date(v.created).toLocaleString()}}</q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-btn>

        <q-btn color="warning" icon="far fa-edit" @click="$emit('reviseRecord', record)">
            <q-tooltip>Edit record</q-tooltip>
        </q-btn>
        <!-- <q-btn color="sx-red"><q-icon name="far fa-trash-alt"></q-icon><q-tooltip>Delete record</q-tooltip></q-btn> -->
    </div>
    <div class="timeline-record" v-html="record.latest.text">
    </div>
    <div>
        <record-file v-bind="f" :key="f.id" v-for="f in record.latest.files"></record-file>
        <!-- {{ record.latest.files }} -->
        <!-- <template  :key="f.id" v-for="f in record.latest.files">
            <q-icon name="far fa-file"></q-icon>
            <span>{{f.name}}</span>
            {{ f }}
        </template> -->
    </div>
    <!-- <div class="flex">
    </div> -->
    <q-dialog :model-value="oldVersion !== null" @hide="oldVersion=null">
        <q-card>
            <q-card-section>
                <record-component view-only :record="{latest: oldVersion}"></record-component>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style>
    .timeline-record img{
        max-width: 100% !important;
        height: auto !important;
    }
</style>

<style scoped>
    .entry-buttons{
        position: absolute;
        top: 0px;
        right: 0px;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs} from "vue";
    import {urls} from "@screenx/core/utils";
    import RecordFile from "./RecordFile";

    export default {
        name: "RecordComponent",
        props: {
            record: Object,
            viewOnly: {
                type: Boolean,
                default: false,
            }
        },
        components: {RecordFile},
        emits: ["reviseRecord"],
        setup(props){
            const {record} = toRefs(props);
            const versions = ref([]);
            const oldVersion = ref(null);

            async function getVersions(){
                versions.value = (await axios.get(
                    await urls("notebook:record-versions", [record.value.pk]),
                )).data.results
            }

            async function getVersion(id){
                oldVersion.value = (await axios.get(
                    await urls("notebook:get-version", [id]),
                )).data.object;
            }

            return {
                versions, getVersions, getVersion, oldVersion
            }
        }
    }
</script>
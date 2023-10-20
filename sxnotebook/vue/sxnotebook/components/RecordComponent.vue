<template>
    <div v-if="!viewOnly" class="entry-buttons flex items-center grid-gap-025">
        <slot name="buttons-left"></slot>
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
                        <q-item-section side>
                            <q-item-label>
                                {{new Date(v.created).toLocaleString()}}
                            </q-item-label>
                            <q-item-label caption>{{v.user}}</q-item-label>
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-btn>

        <q-btn color="warning" icon="far fa-edit" @click="$emit('reviseRecord', record)">
            <q-badge color="red" floating rounded v-if="record.has_concept"></q-badge>
            <q-tooltip>Edit record <template v-if="record.has_concept">(has concept)</template></q-tooltip>
        </q-btn>

    </div>
    <div class="timeline-record" v-html="record.latest.text">
    </div>
    <div class="timeline-record">
        <record-file thumbnail="large" v-bind="f" :key="f.id" v-for="f in filesFiltered"></record-file>
    </div>
    <q-dialog :model-value="oldVersion !== null" @hide="oldVersion=null">
        <q-card>
            <q-card-section>
                <div><h6 class="q-my-md">{{oldVersion.label}}</h6></div>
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

    #timeline .timeline-record *{
        max-width: 100% !important;
        overflow-x: auto;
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
    import {ref, toRefs, computed} from "vue";
    import {urls} from "@screenx/core/utils";
    import RecordFile from "./RecordFile";

    const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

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
                )).data.results;
            }

            async function getVersion(id){
                oldVersion.value = (await axios.get(
                    await urls("notebook:get-version", [id]),
                )).data.object;
            }


            const filesFiltered = computed(function(){
                const inText = new Set();
                for(const [uuid] of record.value.latest.text.matchAll(uuid_re)){
                    inText.add(uuid);
                }
                const res = [];
                for(const f of record.value.latest.files){
                    if(!inText.has(f.id)){
                        res.push(f);
                    }
                }
                return res;
            });

            return {
                versions, getVersions, getVersion, oldVersion, filesFiltered
            }
        }
    }
</script>
<template>
    <div class="relative-position q-px-lg timeline-record q-py-md q-mb-md">
        <div class="fs-07 fw-600 text-sx-light-black flex grid-gap-05 items-center justify-between no-wrap">
            <div class="flex items-center grid-gap-05">
                <span :draggable="recMove"
                    @dragstart="dragStart($event, rec)" @dragMove="dragOver" :class="{'cursor-grab': recMove}">
                    
                    <q-btn size="xs" flat dense icon="fa fa-link" class="q-mr-xs">
                        <q-menu>
                            <q-list>
                                <q-item v-close-popup clickable @click="getLink()">
                                    <q-item-section>
                                        Link to this record
                                    </q-item-section>
                                </q-item>
                                <q-item v-close-popup clickable @click="getLink(rec.latest.pk)">
                                    <q-item-section>
                                        Link to this record version
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                    </q-btn>

                    <i class="far fa-calendar-alt q-mr-xs"></i>
                    {{new Date(rec.latest.created).toLocaleString()}}
                    
                </span>
                
                <div class="flex grid-gap-025 items-center">
                    <a :href="collectionMap[rec.collection].url" v-if="collection === null && rec.collection" @click.prevent="$emit('update:collection', rec.collection)">
                        <q-chip size="sm" color="primary" class="text-sx-white items-center lh-1 q-ma-none">
                            <i class="far fa-copy q-mr-xs"></i>
                            {{collectionMap[rec.collection].name}}
                        </q-chip>
                        <q-tooltip>Collection</q-tooltip>
                    </a>
                    <q-chip size="sm" color="primary" class="text-sx-white items-center lh-1 q-ma-none">
                        <i class="far fa-user q-mr-xs"></i>
                            {{rec.latest.user.fullname}}
                    </q-chip>
                </div>
            </div>
            


            <div v-if="!viewOnly" class="entry-buttons flex items-center grid-gap-025 no-wrap">

                <q-btn dense flat v-if="rec.latest.signed_time" color="sx-blue" icon="fas fa-check-circle" class="q-px-xs">
                    <q-tooltip>Signed by {{rec.latest.signed_by.fullname}} on {{new Date(rec.latest.signed_time).toLocaleString()}}</q-tooltip>
                </q-btn>
                <q-btn flat dense icon="far fa-file-signature" color="sx-blue" v-else-if="supervisor" @click="recSign(rec)" class="q-px-sm">
                    <q-tooltip>Sign record</q-tooltip>
                </q-btn>


                <q-btn dense flat color="sx-black" icon="far fa-history" v-if="rec.versions > 1" class="relative-position">
                    <q-badge rounded floating class="fs-08 fw-600" color="sx-dark-black">
                        {{rec.versions}}
                    </q-badge>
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

                <q-btn dense flat color="warning" icon="far fa-edit" @click="$emit('reviseRecord', rec)">
                    <q-badge color="red" floating rounded v-if="rec.has_concept"></q-badge>
                    <q-tooltip>Edit record <template v-if="rec.has_concept">(has concept)</template></q-tooltip>
                </q-btn>

            </div>


                <!-- <q-btn dense flat color="sx-black" icon="far fa-history" v-if="rec.versions > 1" class="relative-position">
                    <q-badge rounded floating class="fs-08 fw-600" color="sx-dark-black">
                        {{rec.versions}}
                    </q-badge>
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
                </q-btn> -->

                <!-- <q-btn dense flat color="warning" icon="far fa-edit" @click="$emit('reviseRecord', rec)">
                    <q-badge color="red" floating rounded v-if="rec.has_concept"></q-badge>
                    <q-tooltip>Edit record <template v-if="rec.has_concept">(has concept)</template></q-tooltip>
                </q-btn> -->
        </div>
        
        <div class="fw-600 fs-12 q-mt-sm"
            :draggable="recMove" @dragstart="dragStart($event, rec)" @dragMove="dragOver"
            :class="{'cursor-grab': recMove}"
        ><a :href="latestLink">{{ rec.latest.label }}</a>
            <!-- <q-btn
                v-if="hideBody" flat dense round icon="fa fa-caret-right" class="see-body-toggle"
                :class='{"see-body": !seeBody.includes(rec.id)}' @click="seeBodyToggle(rec.id)"
            /> -->
        </div>
    
        <record-component :record="rec" ref="recordRefs" v-if="!hideBody || showBody.includes(rec.id)">
        </record-component>
        <q-dialog :model-value="oldVersion !== null" @hide="oldVersion=null" full-height full-width>
            <q-card>
                <dialog-header>Record version from {{(new Date(oldVersion.created)).toLocaleString()}}</dialog-header>
                <q-card-section>
                    <!-- <div><h6 class="q-my-md">{{oldVersion.label}}</h6></div> -->
                    <notebook-entry view-only :rec="{...rec, latest: oldVersion}" :project="project"></notebook-entry>
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>

</template>

<style scoped>
    .cursor-grab{
        cursor: grab;
    }

    #timeline .timeline-record{
        border-top: solid var(--sx-gray) 5px;
        box-shadow: rgba(0, 0, 0, 0.05) 0px 6px 24px 0px, rgba(0, 0, 0, 0.08) 0px 0px 0px 1px;
        max-width: calc(100vw - 72px);
    }

    @media (min-width: 768px){

        #timeline .timeline-record{
            max-width: calc(100vw - 446px);
        }
    }

    .entry-buttons{
        opacity: 0.7;
    }

    .entry-buttons:hover{
        opacity: 1;
    }

</style>

<script>
    import {ref, toRefs} from "vue";
    import { copyToClipboard, Notify } from 'quasar'
    import axios from "axios";

    import {urls} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordComponent from "./RecordComponent";

    export default {
        name: "NotebookEntry",
        props: {
            project: Object,
            rec: Object,
            // checkConcept: Function,
            recMove: Boolean,
            hideBody: Boolean,
            showBody: Array,
            collection: Object,
            collectionMap: Object,
            supervisor: Boolean,
            viewOnly: {
                type: Boolean,
                default: false,
            },
        },
        emits: ["update:collection", "reviseRecord"],
        components: {RecordComponent, DialogHeader},
        setup(props){
            const {rec, project} = toRefs(props);

            const versions = ref([]);
            const oldVersion = ref(null);
            const latestLink = ref("");
            
            urls("notebook:record", [],
                {
                    project: project.value.id,
                    recid: rec.value.id,
                    version: "latest",
                }
            ).then((lurl)=>{
                latestLink.value = lurl;
            });

            function dragStart(evt, rec){
                evt.dataTransfer.setData(
                    "text/plain",
                    JSON.stringify({
                        recid: rec.id,
                    })
                );
            }

            function dragOver(evt){
                evt.preventDefault();
            }

            async function getVersions(){
                versions.value = (await axios.get(
                    await urls("notebook:record-versions", [rec.value.pk]),
                )).data.results;
            }

            async function getVersion(id){
                oldVersion.value = (await axios.get(
                    await urls("notebook:get-version", [id]),
                )).data.object;
            }

            async function getLink(version=null){
                let ord;
                if(version !== null){
                    ord = (await axios.get(
                        await urls(
                            "notebook:get-version-ord", [version]
                        )
                    )).data.ord;
                }
                const url = await urls("notebook:record", [],
                    {
                        project: project.value.id,
                        recid: rec.value.id,
                        version: version === null ? "latest" : `v${ord}`,
                    }
                );
                const loc = window.location;
                await copyToClipboard(`${loc.protocol}//${loc.host}${url}`);
                Notify.create({
                    message: "Record link coped to clipboard",
                    type: "positive",
                });
            }

            return {
                versions, oldVersion, getVersion, getVersions, dragStart, dragOver, getLink, latestLink
            }
        }
    }
</script>
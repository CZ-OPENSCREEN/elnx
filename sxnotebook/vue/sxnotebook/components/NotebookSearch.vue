<template>
    <div>
        <sx-autocomplete
            v-model="model" dense borderless label="ELN search" outlined
            :loading="loading" bg-color="white" :search="searchNew"
            @select="confirmSearch" @confirm="enterNew" id="eln-search"
        >
            <template #append>
                <q-icon class="fs-1" name="fa fa-search"></q-icon>
            </template>
            <template #result="{props, item}">
                <q-item v-bind="props">
                    <q-item-section>
                        <q-item-label overline>
                            {{item.label}}
                            <b v-if="item.collection_name">({{item.collection_name}})</b>
                            <b class="text-negative" v-if="item.deleted">HIDDEN</b>
                        </q-item-label>
                        <q-item-label class="search-menu-item" v-html="hl(item.matches.slice(0, 2))" />
                    </q-item-section>
                </q-item>
            </template>
        </sx-autocomplete>
        <!-- <q-input
            v-model="model" class="search" dense borderless @focus="focus"
            label="ELN search" outlined @update:model-value="autocomplete"
            :loading="loading" @keydown.enter="enter" @keydown.up="move($event, -1)" @keydown.down="move($event, 1)"
            bg-color="white" ref="input"
        >
            <template #append>
                <q-icon class="fs-1" name="fa fa-search"></q-icon>
            </template>

            <q-menu no-focus no-parent-event v-model="autocompleteMenu" fit id="results-menu">
                <q-list>
                    <q-item
                        v-for="r in results" clickable
                        manual-focus @click="confirmSearch(r)" v-close-popup
                        @mouseenter="focusedMouse.add(r)" @mouseleave="focusedMouse.delete(r)"
                        :focused="focusedAll.has(r)"
                    >
                        <q-item-section>
                            <q-item-label overline>
                                {{r.label}}
                                <b v-if="r.collection_name">({{r.collection_name}})</b>
                                <b class="text-negative" v-if="r.deleted">HIDDEN</b>
                            </q-item-label>
                            <q-item-label v-html="hl(r.matches[0], r.query)"></q-item-label>
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-input> -->
        <q-dialog no-refocus v-model="dialog" @hide="results=null" full-height full-width>
            <q-card>
                <dialog-header>Search results</dialog-header>
                <q-card-section>

                    <div id="search-entries" class="d-grid q-mt-lg full-width" style="max-width: 100%">
                        <div class="d-grid grid-gap-05 search-entry"
                        v-for="(r, idx) in results"
                        :key="r.rec_id"
                        >
                            <div
                                class="search-entry-left flex column no-wrap items-center justify-center grid-gap-025 full-width" style="margin-top: -0.5rem"
                            >
                                <i class="far fa-file-alt fs-12 q-pa-xs text-sx-dark-gray"></i>
                                <div class="full-height q-mb-md search-entry-border"></div>
                            </div>

                            <div>
                                <div class="q-mb-sm"><a class="fs-12 fw-600" href="#" @click.prevent="confirmSearch(r)">{{r.label}}</a></div>
                                <div class="fs-07 fw-600 text-sx-light-black q-mb-md">
                                    {{new Date(r.record_created).toLocaleString()}}
                                    <template v-if="!r.latest">
                                        Version from: {{new Date(r.created).toLocaleString()}}
                                    </template>
                                    <template v-if="r.deleted">
                                        <q-chip size="sm" color="sx-red" class="text-sx-white items-center lh-1 q-ma-none">
                                            <i class="fas fa-power-off q-mr-xs"></i>
                                            {{new Date(r.deleted).toLocaleString()}}
                                            <q-tooltip>Hidden</q-tooltip>
                                        </q-chip>
                                    </template>
                                </div> 
                                <div>
                                    <p v-for="m in r.matches" v-html="hl([m])"></p>
                                </div>
                            </div>

                        </div>
                    </div>

                    <!-- <q-timeline id="search-results-timeline" color="accent" class="q-mt-lg q-px-md">
                        <q-timeline-entry
                            v-for="r in results" :key="r.rec_id"
                            icon="far fa-text"
                        >  
                            <template #title>
                                <a href="#" @click.prevent="confirmSearch(r)">{{r.label}}</a>
                            </template>
                            <template #subtitle>
                                {{new Date(r.record_created).toLocaleString()}}
                                <template v-if="!r.latest">
                                    Version from: {{new Date(r.created).toLocaleString()}}
                                </template>
                                <template v-if="r.deleted">
                                    <span class="text-negative">DELETED</span> on {{new Date(r.deleted).toLocaleString()}}
                                </template>
                            </template>
                            <div>
                                <p v-for="m in r.matches" v-html="hl(m, r.query)"></p>
                            </div>
                        </q-timeline-entry>
                    </q-timeline> -->
                </q-card-section>
            </q-card>   
        </q-dialog>
    </div>
</template>

<style>
    #search-entries .highlight, #results-menu .highlight, .search-menu-item .highlight{
        background-color: yellow;
    }

    .search.q-field--dense .q-field__control, .q-field--dense .q-field__marginal{
        height: 36px;
    }

    #eln-search{
        width: 215px;
    }

</style>

<style scoped>
    .search{
        /*min-width: 300px;*/
    }

    .search-entry-border{
        width: 1px; 
        border-left: dashed #d2d2d2 1px;
    }

    #search-entries .search-entry{
        grid-template-columns: 2rem auto;
    }

    .search-result-header{

    }
</style>

<script>
    import {ref, toRefs, nextTick, computed} from "vue";
    import {Notify, debounce} from "quasar";
    import axios from "axios";
    import SxAutocomplete from "@screenx/core/components/Autocomplete.vue";
    import {urls, highlight, safeHtml} from "@screenx/core/utils.js";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";

    export default {
        props: ["project", "collection"],
        emits: ["searchSelect"],
        components: {DialogHeader, SxAutocomplete},
        setup(props, {emit}){
            const {project, collection} = toRefs(props);
            const model = ref("");
            const results = ref([]);
            const loading = ref(false);
            const dialog = ref(false);
            // const select = ref(null);
            // const searchVal = ref('');
            // const autocompleteMenu = ref(false);

            // async function search(val){
            //     loading.value = true;
            //     if(val && val.length > 1){
            //         const res = (await axios(
            //             await urls("notebook:search"), {
            //                 params: {
            //                     project: project.value.pk,
            //                     collection: collection.value?.pk,
            //                     q: val,
            //                 }
            //             }
            //         )).data.result;
            //         results.value = res;
            //     }
            //     loading.value = false;
            // }

            async function searchNew(val){
                loading.value = true;
                let res = null;
                if(val && val.length > 1){
                    res = (await axios(
                        await urls("notebook:search-autocomplete"), {
                            params: {
                                autocomplete: 1,
                                project: project.value?.pk,
                                collection: collection.value?.pk,
                                q: val,
                            }
                        }
                    )).data.result;
                }
                loading.value = false;
                return res;
            }

            // async function autocomplete(val){
            //     if(val.length > 1){
            //         await search(val);
            //         if(results.value.length > 0){
            //             autocompleteMenu.value = true;
            //         }
            //     }
            //     else{
            //         results.value = [];
            //     }
            // }

            /** @param {{ highlighted: string[], other: string[] }[]} m */
            function hl(m){

                return m.map(fragment =>
                    fragment.other.map((str, i) => safeHtml`${str}<span class='highlight'>${fragment.highlighted[i] ?? ''}</span>`)
                                  .join("")
                ).join(" … ")
            }

            // async function enter(){
            //     if(focusedIdx.value != null){
            //         confirmSearch(results.value[focusedIdx.value])
            //         // Notify.create({
            //         //     message: "Go to record or whatever",
            //         //     type: "info",
            //         // });
            //     }
            //     else{
            //         await search(model.value);
            //         if(results.value.length){
            //             dialog.value = true;
            //         }
            //         else{
            //             Notify.create({
            //                 message: "No results",
            //                 type: "info",
            //             });
            //         }
            //     }
            // }

            function enterNew(res){
                if(res.length){
                    results.value = res;
                    dialog.value = true;
                    model.value = "";
                }
                else{
                    Notify.create({
                        message: "No results",
                        type: "info",
                    });
                }
            }

            // function focus(){
            //     autocomplete(model.value);
            // }

            // const focusedIdx = ref(null);
            // const focusedMouse = ref(new Set());
            // const focusedAll = computed(function(){
            //     const res = new Set([...focusedMouse.value, ]);
            //     if(focusedIdx.value !== null && focusedIdx.value < results.value.length){
            //         res.add(results.value[focusedIdx.value]);
            //     }
            //     return res;
            // });


            // function move(evt, d){
            //     if(results.value.length){
            //         evt.preventDefault();
            //         if(focusedIdx.value === null){
            //             focusedIdx.value = d == 1 ? 0 : results.value.length - 1;
            //         }
            //         else{
            //             let nv = focusedIdx.value + d;
            //             if(nv < 0 || nv >= results.value.length){
            //                 nv = null
            //             }
            //             focusedIdx.value = nv;
            //         }
            //     }
            // }

            // const input = ref(null);

            function confirmSearch(r){
                emit("searchSelect", r);
                // input.value.blur();
                model.value = "";
                // autocompleteMenu.value = false;
                // dialog.value = false;
            }

            return {
                model, searchNew, enterNew, results, hl, loading, dialog, confirmSearch,
                // input, search, enter, autocomplete: debounce(autocomplete), autocompleteMenu, focusedMouse, focusedAll, move, select, focus, 
            }
        }
    }
</script>

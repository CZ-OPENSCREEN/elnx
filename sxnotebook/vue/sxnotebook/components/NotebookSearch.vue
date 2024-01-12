<template>
    <div>
        <q-input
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
                                <b class="text-negative" v-if="r.deleted">DEL</b>
                            </q-item-label>
                            <q-item-label v-html="hl(r.matches[0], r.query)"></q-item-label>
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-input>
        <q-dialog no-refocus v-model="dialog" @hide="results=null" full-height full-width>
            <q-card>
                <dialog-header>Search results</dialog-header>
                <q-card-section>
                    <q-timeline id="search-results-timeline" color="accent" class="q-mt-lg q-px-md">
                        <q-timeline-entry
                            v-for="r in results"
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
                    </q-timeline>
                </q-card-section>
            </q-card>   
        </q-dialog>
    </div>
</template>

<style>
    #search-results-timeline .highlight, #results-menu .highlight{
        background-color: yellow;
    }

    .search.q-field--dense .q-field__control, .q-field--dense .q-field__marginal{
        height: 36px;
    }

</style>

<style scoped>
    .search{
        /*min-width: 300px;*/
    }
</style>

<script>
    import {ref, toRefs, nextTick, computed} from "vue";
    import {Notify, debounce} from "quasar";
    import axios from "axios";
    import {urls, highlight} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";

    export default {
        props: ["project", "collection"],
        emits: ["searchSelect"],
        components: {DialogHeader},
        setup(props, {emit}){
            const {project, collection} = toRefs(props);
            const model = ref("");
            const results = ref([]);
            const loading = ref(false);
            const dialog = ref(false);
            const select = ref(null);
            const searchVal = ref('');
            const autocompleteMenu = ref(false);

            async function search(val){
                loading.value = true;
                if(val && val.length > 1){
                    const res = (await axios(
                        await urls("notebook:search"), {
                            params: {
                                project: project.value.pk,
                                collection: collection.value?.pk,
                                q: val,
                            }
                        }
                    )).data.result;
                    results.value = res;
                }
                loading.value = false;
            }

            async function autocomplete(val){
                if(val.length > 1){
                    await search(val);
                    if(results.value.length > 0){
                        autocompleteMenu.value = true;
                    }
                }
                else{
                    results.value = [];
                }
            }

            function hl(m, query){
                return highlight(m, query);
            }

            async function enter(){
                if(focusedIdx.value != null){
                    confirmSearch(results.value[focusedIdx.value])
                    // Notify.create({
                    //     message: "Go to record or whatever",
                    //     type: "info",
                    // });
                }
                else{
                    await search(model.value);
                    if(results.value.length){
                        dialog.value = true;
                    }
                    else{
                        Notify.create({
                            message: "No results",
                            type: "info",
                        });
                    }
                }
            }

            function focus(){
                autocomplete(model.value);
            }

            const focusedIdx = ref(null);
            const focusedMouse = ref(new Set());
            const focusedAll = computed(function(){
                const res = new Set([...focusedMouse.value, ]);
                if(focusedIdx.value !== null && focusedIdx.value < results.value.length){
                    res.add(results.value[focusedIdx.value]);
                }
                return res;
            });


            function move(evt, d){
                if(results.value.length){
                    evt.preventDefault();
                    if(focusedIdx.value === null){
                        focusedIdx.value = d == 1 ? 0 : results.value.length - 1;
                    }
                    else{
                        let nv = focusedIdx.value + d;
                        if(nv < 0 || nv >= results.value.length){
                            nv = null
                        }
                        focusedIdx.value = nv;
                    }
                }
            }

            const input = ref(null);

            function confirmSearch(r){
                input.value.blur();
                model.value = "";
                emit("searchSelect", r);
                autocompleteMenu.value = false;
                dialog.value = false;
            }

            return {
                model, search, results, hl, loading, dialog, enter, select, focus,  // blur, // , autocomplete
                autocomplete: debounce(autocomplete), autocompleteMenu, focusedMouse, focusedAll, move, confirmSearch,
                input,
            }
        }
    }
</script>
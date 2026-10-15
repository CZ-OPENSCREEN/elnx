<template>
    <div>
        <sx-autocomplete
            v-model="model" dense borderless :label="label" outlined
            :loading="loading" bg-color="white" :search="searchNew"
            @select="confirmSearch" @confirm="enterNew"
        >
            <template #append>
                <q-icon class="fs-1" name="sym_o_search"></q-icon>
            </template>
            <template #result="{props, item}">
                <q-item v-bind="props" style="width: 100%; max-width: 600px; border-top: solid 1px var(--sx-gray)">
                    <q-item-section>
                        <q-item-label class="fs-08 flex items-center grid-gap-025">
                            <q-icon name="sym_o_description"></q-icon>
                            <span class="fw-600 fs-08 text-primary">{{item.label}}</span>
                            <b v-if="item.collection_name">({{item.collection_name}})</b>
                            <b class="text-negative" v-if="item.deleted">HIDDEN</b>
                        </q-item-label>
                        <q-item-label class="search-menu-item fs-07" v-html="hl(item.matches.slice(0, 2))" />
                    </q-item-section>
                </q-item>
            </template>
            <template #result0="{searchQuery}">
                <q-item clickable @click="enterNew(searchQuery)">
                    <q-item-section>
                        <q-item-label>
                            <i>Keyword search for "<b>{{searchQuery}}</b>" will return {{lastAutocompleteResult.expected_result_count}} results</i>
                        </q-item-label>
                    </q-item-section>
                </q-item>
            </template>
        </sx-autocomplete>

        <search-results-dialog v-if="onSearch == null && dialog"
                               v-model="dialog"
                               :initial-query="pendingQuery"
                               :initial-projects="initialProjects"
                               :initial-collections="initialCollections" />
    </div>
</template>

<style scoped>
    div > :global(.highlight){
        background-color: yellow;
        color: black
    }

    .search.q-field--dense .q-field__control, .q-field--dense .q-field__marginal{
        height: 36px;
    }
</style>

<script>
    import {ref, toRefs, computed, watch} from "vue";
    import axios from "axios";
    import SxAutocomplete from "@screenx/core/components/Autocomplete.vue";
    import SearchResultsDialog from "./SearchResultsDialog.vue";
    import {urls, safeHtml} from "@screenx/core/utils.js";
    import {searchResultHighlight} from "./utils";

    export default {
        props: {
            project: Number,
            collection: Number,
            label: {type: String, default: "ELN search"},
            modelValue: String,
            onSearch: Function,
        },
        emits: ["searchSelect", "search", "update:modelValue"],
        components: {SxAutocomplete, SearchResultsDialog},
        setup(props, {emit}){
            const {project, collection, label, modelValue, onSearch} = toRefs(props);
            const model = ref(modelValue.value || "");
            const loading = ref(false);
            const dialog = ref(false);
            const pendingQuery = ref("");
            const lastAutocompleteResult = ref(null)

            watch(modelValue, v => { if (v !== undefined) model.value = v; }); // TODO: defineModel requires <script setup>?
            watch(model, v => emit("update:modelValue", v));

            const initialProjects = computed(() =>
                project.value ? [project.value] : []
            )
            const initialCollections = computed(() =>
                collection.value ? [collection.value] : []
            )

            async function searchNew(val, signal){
                loading.value = true;
                try {
                    if(val && val.length > 1){
                        const { data } = await axios(
                            await urls("notebook:search-autocomplete"), {
                                signal,
                                params: {
                                    autocomplete: 1,
                                    project: project.value,
                                    collection: collection.value,
                                    q: val,
                                },
                            }
                        )
                        lastAutocompleteResult.value = data
                        return data.result
                    }
                    return null
                } finally {
                    loading.value = false
                }
            }

            function enterNew(res){
                if(model.value){
                    if(onSearch.value) {
                        emit("search", model.value);
                    } else {
                        pendingQuery.value = model.value;
                        // model.value = "";
                        dialog.value = true;
                    }
                }
            }

            function confirmSearch(r){
                emit("searchSelect", r);
                // model.value = "";
            }

            return {
                model, searchNew, enterNew, loading, dialog, confirmSearch,
                pendingQuery, initialProjects, initialCollections, label, onSearch,
                hl: searchResultHighlight,
                lastAutocompleteResult,
            }
        }
    }
</script>

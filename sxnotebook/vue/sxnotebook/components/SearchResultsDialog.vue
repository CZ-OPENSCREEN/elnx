<template>
    <q-dialog v-model="open" full-height full-width @show="onShow">
        <q-card class="flex column no-wrap">
            <dialog-header>
                Search results
                <!-- <q-badge>{{results?.length}}</q-badge> -->
                {{!results ? '' :
                    `(${results.length == 100 ? "99+" : results.length} /
                    ${stats.projects.values().reduce((a, b) => a + b.count, 0)})`}}
            </dialog-header>

            <q-card-section class="main">
                <aside class="flex column no-wrap q-py-md q-px-sm grid-gap-1">
                    <div>
                        <notebook-search v-model="query"
                                         @search-select="selectResult"
                                         @search="doSearch" />
                    </div>

                    <div class="column no-wrap grid-gap-1 overflow-auto q-px-xs" style="overflow: auto;">
                        <div v-if="stats.tags.size" class="q-mb-sm">
                            <div class="text-subtitle2">
                                <q-icon name="mdi-tag-multiple" class="q-mr-xs" />
                                Tags
                            </div>

                            <div v-for="t in sortByCount(stats.tags.values())" :key="t.id" class="full-width">
                                <FilterItem v-model="filterTags"
                                            :val="t.name" :label="t.name" :count="t.count"
                                            @change="doSearch" />
                            </div>
                        </div>

                        <div v-if="stats.users.size" class="q-mb-sm">
                            <div class="text-subtitle2">
                                <q-icon name="sym_o_group" class="q-mr-xs" />
                                Authors
                            </div>

                            <FilterItem v-for="u in sortByCount(stats.users.values())" :key="u.id"
                                        v-model="filterUsers"
                                        :val="u.id" :label="userName(u)" :count="u.count"
                                        @change="doSearch" />
                        </div>

                        <div v-if="groupedProjects.length">
                            <div class="text-subtitle2">
                                <project-icon class="q-mr-xs" size="16px" />
                                Projects & Collections
                            </div>

                            <q-tree :nodes="groupedProjects" node-key="key"
                                    :default-expand-all="stats.projects.size <= 5 || stats.collections.size <= 20"
                                    v-model:ticked="projectFilterKeys"
                                    tick-strategy="leaf"
                                    dense no-transition
                                    style="max-width: 100%;">
                                <template #header-project="node">
                                    <div class="full-width flex items-center justify-between no-wrap grid-gap-05">
                                        <span class="text-sx-black"><span class="fs-08 fw-600">{{node.node.id}}</span>: 
                                            <text-ellipsis :unfoldable="false" :value="node.node.name" :maxLength="15"></text-ellipsis>
                                        </span>
                                        <q-badge color="primary" text-color="white" class="fw-600 q-ml-xs">{{ node.node.count }}</q-badge>
                                    </div>
                                </template>
                                <template #header-collection="node">
                                    <div class="full-width flex items-center justify-between no-wrap grid-gap-05">
                                        <span class="text-sx-black fs-08">
                                            <text-ellipsis :unfoldable="false" :value="node.node.name" :maxLength="15"></text-ellipsis>
                                        </span>
                                        <q-badge color="primary" text-color="white" class="fw-600 q-ml-xs">{{ node.node.count }}</q-badge>
                                    </div>
                                </template>
                            </q-tree>
                        </div>
                    </div>
                </aside>

                <main class="col q-pa-md overflow-auto">
                    <div class="flex items-center wrap grid-gap-05 text-caption">
                        <div v-if="filterProjects.size">
                            Projects: {{ [...filterProjects].map(id => stats.projects.get(id)?.name ?? String(id)).join(', ') }}
                            <q-btn flat dense round size="sm" icon="sym_o_close"
                                   @click="filterProjects.clear(); _doSearch()">
                                <q-tooltip>Clear project filters</q-tooltip>
                            </q-btn>
                        </div>
                        <div v-if="filterCollections.size">
                            Collections: {{ [...filterCollections].map(id => stats.collections.get(id)?.name ?? id).join(', ') }}
                            <q-btn flat dense round size="sm" icon="sym_o_close"
                                   @click="filterCollections.clear(); _doSearch()">
                                <q-tooltip>Clear collection filters</q-tooltip>
                            </q-btn>
                        </div>
                        <div v-if="filterTags.size">
                            Tags: {{ [...filterTags].join(', ') }}
                            <q-btn flat dense round size="sm" icon="sym_o_close"
                                   @click="filterTags.clear(); _doSearch()">
                                <q-tooltip>Clear tag filters</q-tooltip>
                            </q-btn>
                        </div>
                        <div v-if="filterUsers.size">
                            Authors:
                            {{ [...filterUsers].map(id => {
                                const user = stats.users.get(id)
                                return user ? userName(user) : id
                            }).join(', ') }}
                            <q-btn flat dense round size="sm" icon="sym_o_close"
                                   @click="filterUsers.clear(); _doSearch()">
                                <q-tooltip>Clear author filters</q-tooltip>
                            </q-btn>
                        </div>
                    </div>

                    <q-spinner v-if="loading" color="primary" size="40px" class="q-mt-xl q-mx-auto block" />

                    <div v-else-if="!results.length" class="text-center text-grey q-pt-xl">
                        <q-icon name="sym_o_search" class="q-mb-md block" style="font-size: 3rem;" />
                        <div>No results found</div>
                    </div>

                    <div v-else class="results-grid">
                        <q-card v-for="r in results" :key="r.rec_id" class="result-card q-pa-sm sx-shadow" clickable>
                            <q-card-section class="q-pa-xs">
                                <a :href="safeURI`/notebook/${r.project_id}/rec-${r.rec_id}/latest`" style="text-decoration: none" target="_blank" 
                                class="d-grid grid-gap-05">
                                <div class="flex justify-between items-start q-mb-xs flex-wrap grid-gap-05">
                                    <span class="text-weight-bold" style="flex: 1 0">
                                        {{ r.label }}
                                    </span>
                                    <q-chip v-if="r.approved_time" size="sm" color="positive" text-color="white" class="q-ma-none">
                                        <q-icon name="sym_o_check_circle" class="q-mr-xs" />
                                        Approved
                                    </q-chip>
                                    <q-chip v-for="tag in r.tags" :key="tag" size="sm" color="primary" text-color="white" class="q-ma-none">
                                        <q-icon name="mdi-tag" class="q-mr-xs" />{{ tag }}
                                    </q-chip>
                                </div>
                                <div class="row text-caption text-grey-7">
                                    <div class="col-6 flex items-center no-wrap" style="gap: 4px;">
                                        <project-icon size="12px" class="q-mr-xs" style="vertical-align:middle"/>
                                        {{r.project_name}}
                                    </div>

                                    <div class="col-6">
                                        <q-icon name="sym_o_person" class="q-mr-xs" />
                                        {{userName(stats.users.get(r.user_id))}}
                                    </div>

                                    <div class="col-6">
                                        <q-icon name="sym_o_content_copy" class="q-mr-xs" />
                                        {{r.collection_name}}
                                    </div>

                                    <div class="col-6">
                                        <q-icon name="sym_o_calendar_month" class="q-mr-xs" />
                                        {{formatDate(r.record_created)}}
                                    </div>
                                </div>
                                <div class="result-matches" v-for="match in r.matches" v-html="searchResultHighlight([match])"></div>
                                </a>
                            </q-card-section>
                        </q-card>
                    </div>
                </main>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style scoped>

.main {
    display: flex;
    flex-direction: row;
    overflow: hidden;
}
.main > aside {
    width: 260px;
    border-right: 1px solid #e0e0e0;
    height: 100%;
}
@media (max-width: 599.98px) {
    .main {
        flex-direction: column;
    }
    .main > aside {
        width: 100%;
        height: initial;
        border: none;
    }
}
.results-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(calc(min(400px, 100%)), 1fr));
    gap: 1rem;
}
.result-card {
    cursor: pointer;
}
.result-card:hover {
    background-color: #f5f5f5;
}
.result-matches {
    border-top: 1px solid var(--sx-gray);
    padding-top: 0.25rem;
    padding-bottom: 0.25rem;
    font-size: 0.8rem;
    color: #666;
    line-height: 1.4;
    overflow: hidden;
}
.result-matches :deep(.highlight) {
    background-color: yellow;
    padding: 0 2px;
}
</style>

<script setup>
import { ref, computed, reactive } from 'vue'
import { Notify } from 'quasar'
import axios from 'axios'
import DialogHeader from '@screenx/core/components/DialogHeader.vue'
import NotebookSearch from './NotebookSearch.vue'
import ProjectIcon from './ProjectIcon.vue'
import FilterItem from './SearchFilterItem.vue'
import { urls, safeHtml, keySort, safeURI } from '@screenx/core/utils.js'
import { searchResultHighlight } from './utils'
import sortBy from 'lodash/sortBy'
import throttle from 'lodash/throttle'
import TextEllipsis from "@screenx/core/components/TextEllipsis.vue"

const props = defineProps({
    initialQuery: String,
    initialProjects: { type: Array, default: () => [] },
    initialCollections: { type: Array, default: () => [] },
})

const open = defineModel()

const query = ref('')
const results = ref([])
const loading = ref(false)
const filterProjects = ref(new Set())
const filterCollections = ref(new Set())
const filterTags = ref(new Set())
const filterUsers = ref(new Set())
const stats = reactive({ projects: new Map(),
                         collections: new Map(),
                         tags: new Map(),
                         users: new Map() })

const projectFilterKeys = computed({
    get() {
        return [...filterProjects.value.values().map(id => `p${id}`),
                ...filterCollections.value.values().map(id => `c${id}`)]
    },
    set(vals) {
        filterProjects.value = new Set(vals.filter(v => v.startsWith('p')).map(v => +v.slice(1)))
        filterCollections.value = new Set(vals.filter(v => v.startsWith('c')).map(v => +v.slice(1)))
        _doSearch()
    }
})

const groupedProjects = computed(() => {
    if (!stats.projects.size) return []
    const collectionsByProject = Map.groupBy(stats.collections.values(), c => c.project_id)
    return sortByCount(
        stats.projects.values().map(p => ({
            ...p,
            key: 'p' + p.id,
            header: 'project',
            children: sortByCount(collectionsByProject.get(p.id)?.map(c => ({
                ...c,
                key: 'c' + c.id,
                header: 'collection',
            })))
        })).filter(p => p.children.length || p.count > 0)
    )
})

function userName(u) {
    if (u == null) return null
    return `${u.first_name ?? ''} ${u.last_name ?? ''}`.trim() || u.username
}
function formatDate(d) {
    return d ? new Date(d).toLocaleDateString('sv') : ''
}

function sortByCount(xs) {
    if (!xs) return []
    return sortBy([...xs], [x => -x.count, 'name', 'id'])
}

function buildParams() {
    const p = new URLSearchParams([['q', query.value], ['limit', '100']])
    filterProjects.value.forEach(v => p.append('project', v))
    filterCollections.value.forEach(v => p.append('collection', v))
    filterTags.value.forEach(v => p.append('tag', v))
    filterUsers.value.forEach(v => p.append('user', v))
    return p
}

async function _doSearch() {
    if (!query.value?.trim()) {
        results.value = []
        return
    }
    loading.value = true
    try {
        const { data } = await axios.get(`${await urls('notebook:search')}?${buildParams()}`)
        results.value = data.result ?? []
        clearUnusedStats()
        for (const proj of data.stats.projects) {
            stats.projects.set(proj.id, proj)
        }
        for (const coll of data.stats.collections) {
            stats.collections.set(coll.id, coll)
        }
        for (const tag of data.stats.tags) {
            stats.tags.set(tag.name, tag)
        }
        for (const user of data.stats.users) {
            stats.users.set(user.id, user)
        }
    } catch (e) {
        Notify.create({ message: 'Search failed', type: 'negative' })
        results.value = []
    } finally {
        loading.value = false
    }
}

// not debounce as we want updates be immediate
// DO NOT use the Quasar implementation of throttle as it triggers only on the leading edge
// lodash triggers on both edges by default:
const doSearch = throttle(_doSearch, 500, { leading: true, trailing: true })

/** @param {Map} map
  * @param {Set} set */
function clearExcept(map, set) {
    for (const id of [...map.keys()]) {
        if (!set.has(id)) {
            map.delete(id)
        } else {
            map.get(id).count = 0
        }
    }
}

function clearUnusedStats() {
    // keep filtered objects to allow unticking their checkboxes
    clearExcept(stats.collections, filterCollections.value)
    clearExcept(stats.tags, filterTags.value)
    clearExcept(stats.users, filterUsers.value)
    // keep projects which have selected collections, otherwise collections aren't visible
    clearExcept(stats.projects,
        new Set(filterProjects.value)
            .union(new Set(stats.collections.values().map(c => c.project_id))
    ))
}

function onShow() {
    query.value = props.initialQuery || ''
    filterProjects.value = new Set(props.initialProjects || [])
    filterCollections.value = new Set(props.initialCollections || [])
    filterTags.value = new Set()
    filterUsers.value = new Set()
    results.value = []
    clearUnusedStats()
    if (query.value) doSearch()
}

function selectResult(r) {
    const url = safeURI`/notebook/${r.project_id}/rec-${r.rec_id}/latest`
    window.open(url, '_blank').focus()
}
</script>

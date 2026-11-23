<template>
    <screenx-template :embedded="embedded">
        <template v-for="(tc, tcn) in templateComponents" #[tcn]>
            <component :is="tc" :add-filter="addFilter" :cfg="cfg" />
        </template>

        <template #page>
            <div id="top-nav" :style="{top: embedded ? 0 : `${headerHeight}px`}" class="flex q-py-sm q-px-md justify-between items-center grid-gap-05">
                <div class="flex grid-gap-025">
                    <div class="sx-view-title">
                        <q-icon :name="cfg.icon || 'mdi-circle'" class="q-mr-sm" color="accent"/>
                        {{ cfg.viewTitle }}
                    </div>
                    <q-btn icon="mdi-plus-thick" size="md" color="accent" unelevated v-bind="addItemCfg()" v-if="cfg.addObject && cfg.permissions.add" aria-label="Add new">
                        <q-tooltip>Add new</q-tooltip>
                    </q-btn>

                    <hover-dropdown v-if="actions.length || (BrowseActions && !cfg.actionsEmptyHide)" icon="sym_o_menu" color="primary">
                        <template #menu="{events}">
                            <component
                                :is="BrowseActions" v-if="BrowseActions" :events="events" :actions="actions"
                                :edit="edit" :batchEdit="openBatchEdit"
                                v-model:config="config" :cfg="cfg" :objectsPage="objectsPage"
                            ></component>
                            <q-list v-bind="events" v-else>
                                <q-item v-bind="a.itemCfg || {}" v-for="a in actions" :key="a.label">
                                    <q-item-section avatar>
                                        <q-icon :name="a.icon"></q-icon>
                                    </q-item-section>
                                    <q-item-section>{{a.label}}</q-item-section>
                                </q-item>
                            </q-list>
                        </template>
                    </hover-dropdown>
                    <slot name="top-left" :add-filter="addFilter">
                        <component :is="TopLeftComponent" v-if="TopLeftComponent" :add-filter="addFilter" :cfg="cfg" />
                    </slot>
                </div>
                <div class="flex items-center grid-gap-05">
                    <q-select
                        dense class="on-page q-mr-sm" :options="onPageChoices" v-model="onPage" label="On page" :input-debounce="100"
                        use-input :style="{width: '30px'}" @new-value="onPageNV" @filter="onPageFilter"
                    ></q-select>

                    <q-pagination class="pagination" id="browse-pagination"
                        :max-pages="2"
                        active-color='primary'
                        :max="pages"
                        v-model="page"
                        size="0.8rem"
                    />

                    <div>
                        <span class="fw-600 fs-08">{{recFirst + 1}} - {{recLast}}</span> / <span class="sx-badge fw-600 bg-accent">{{records}}</span>
                        <q-popup-edit v-model="page" v-slot="scope" auto-save :validate="val=>val>=1 && val<=pages">
                            <q-input
                                type="number" v-model.number="scope.value" @keyup.enter="scope.set"
                                label="Page" min="1" :max="pages" step="1" autofocus
                                @focus="input=>input.target.select()"
                            />
                        </q-popup-edit>
                    </div>
                </div>
                <div class="flex items-center grid-gap-025">
                    <slot name="top-right" :add-filter="addFilter">
                        <component
                            v-model:stats-on="statsOn" :is="TopRightComponent" v-if="TopRightComponent"
                            :add-filter="addFilter" :cfg="cfg" :activeIds="queryIds"
                        />
                    </slot>
                    <q-btn
                        :icon="'sym_o_pie_chart'"
                        size="md"
                        :color="!statsOn ? 'primary' : 'sx-green'"
                        unelevated
                        @click="statsOn=!statsOn"
                        v-if="statsEnabled"
                    >
                        <q-tooltip v-if="!statsOn">Show statistics</q-tooltip>
                        <q-tooltip v-else>Hide statistics</q-tooltip>
                    </q-btn>
                    <q-btn
                        size="md"
                        :icon="table ? 'sym_o_grid_on' : 'sym_o_list_alt'"
                        color="primary" @click="table = !table; statsOn=false"
                        v-if="cfg.view_switch"
                    >
                        <q-tooltip>Switch table / objects view</q-tooltip>
                    </q-btn>

                    <component v-if="cfg.exports.length" :is="ExportComponent" :cfg="cfg" :ids="exportIds"></component>
                </div>
            </div>
            <!-- <q-card class="q-ma-md" v-if="statsOn">
                <statistic-component
                    :activeIds="queryIds"
                    :filterList="filterForStats"
                    :cfg="cfg"
                    :ids="ids"
                />
            </q-card> -->
            <q-card class="q-ma-md" v-if="statsOn">
                <slot>
                    <component :is="StatisticComponent" v-if="StatisticComponent && filterList.length > 0"
                        :activeIds="queryIds"
                        :statUrl="cfg.urls.getStats"
                        :cfg="cfg"
                        :ids="ids"
                        :filters="filterList"
                        :stats="statsOn"
                        :add-filter="addFilter"
                    />
                        <!-- :hooks="tilHooks" -->
                </slot>
            </q-card>
            <template v-if="objectsPage.length">
                <q-table
                    v-if="table"
                    class="q-pa-sm"
                    :rows="objectsPage" :columns="tableColsHooks"
                    :table-header-style="{ backgroundColor: 'var(--q-primary)', color: 'white', textTransform: 'uppercase' }"
                    :pagination="{sortBy, descending: sortOrder, page, rowsPerPage: onPage, rowsNumber: records}"
                    @update:pagination="sortBy=$event.sortBy; sortOrder=$event.descending" @request="onRequest"
                    hide-bottom
                >

                    <template v-slot:[`header-cell-${cp.name}`]="props" v-for="cp in tableCols" :key="cp.name">
                        <q-th :props="props">
                            {{cp.label}}
                            <q-tooltip v-if="cp.tooltip">
                                {{cp.tooltip}}
                            </q-tooltip>
                        </q-th>
                    </template>


                    <template v-slot:[`body-cell-${name}`]="props" v-for="(cp, name) in tableCells" :key="name">
                        <component :is="cp" :props="props" @add-filter="addFilter" v-bind="colComponentAttrs[name] || {}" />
                    </template>

                    <template v-slot:[`body-cell-${cfg.table.idCol.name}`]="props">
                        <q-td :props="props" class="fw-600" style="width: 75px">
                            <a :href="`${cfg.urls.detail.replace('0000', props.row[cfg.table.idCol.field])}`">
                                {{props.row[cfg.table.idCol.field]}}
                            </a>
                            <q-btn
                                class="q-ml-md" size="sm" icon="sym_o_open_in_full" color="primary"
                                dense flat @click="showDetail(props.row.pk)" v-if="!cfg.table.actionsPosition"
                            >
                                <q-tooltip>Expand</q-tooltip>
                            </q-btn>
                        </q-td>
                    </template>

                    <template #body-cell-actions="props">

                        <q-td :props="props" style="width: 120px">
                            <component
                                :is="ObjectActions" @tag-edit="tagEdit=props.row.pk" @edit="edit"
                                :cfg="cfg" :object="props.row" type="table" :no-expand="!cfg.table.actionsPosition"
                                @detail="showDetail(props.row.pk)"
                            />
                        </q-td>
                    </template>
                </q-table>
                <template v-else>
                    <div id="objects" :data-model="cfg.modelName" class="flex grid-gap-15">
                        <component
                            :is="RowComponent" v-for="obj in objectsPage" :key="obj.pk" :object="obj" :filters="filters"
                            :labels="labels" :cfg="cfg"
                            @detail="showDetail(obj.pk)" @edit="edit" :config="config"
                            @add-filter="addFilter" @tag-edit="tagEdit=obj.pk" :object-actions="ObjectActions"
                        >
                            <template #actions>
                                <component
                                    :is="ObjectActions" @tag-edit="tagEdit=obj.pk" @edit="edit"
                                    :cfg="cfg" :object="obj" type="tile"
                                    @detail="showDetail(obj.pk)"
                                    @success="refreshPage();"
                                />
                            </template>
                        </component>
                    </div>
                </template>
            </template>

            <q-banner v-else class="sx-hint q-ma-md q-pa-md">
                <div class="flex items-center grid-gap-05 fs-1">
                    <q-icon name="sym_o_info" class="fs-2" />
                    <div>There are no <span class="fw-600">{{ cfg.viewTitle.toLowerCase() }}</span> here.</div>

                    <div v-if="cfg.addObject && cfg.permissions.add" class="flex grid-gap-1 items-center">
                        You can start by adding one here
                        <q-btn icon="sym_o_add" size="md" stretch dense color="sx-dark-green" unelevated v-bind="addItemCfg()" class="q-px-sm fs-08">
                            <span class="q-ml-sm">Add new {{ cfg.viewTitle.toLowerCase() }}</span>
                            <q-tooltip>Add new</q-tooltip>
                        </q-btn>
                    </div>
                </div>

            </q-banner>

            <q-dialog v-model="detailDialog" full-width full-height @hide="configCopy=null">
                <q-card>
                    <q-inner-loading :showing="detailCfg===null">
                        <q-spinner  size="50px" color="primary"></q-spinner>
                    </q-inner-loading>
                    <template v-if="detailCfg">
                        <dialog-header>
                            Detail of {{cfg.modelName}} {{ detailCfg.object._label }}
                            <template #right>
                                <q-btn
                                    icon="sym_o_chevron_left" flat :disable="idsPage[0] == detailCfg.object.pk"
                                    @click="showDetail(idsPage[idsPage.indexOf(detailCfg.object.pk) - 1], true)"
                                />
                                <q-btn
                                    icon="sym_o_chevron_right" flat :disable="idsPage[idsPage.length - 1] == detailCfg.object.pk"
                                    @click="showDetail(idsPage[idsPage.indexOf(detailCfg.object.pk) + 1], true)"
                                />
                            </template>
                        </dialog-header>
                        <q-card-section>
                            <component
                                :is="DetailComponent" v-bind="detailCfg" :cfg="cfg" :config="configCopy"
                                @update:config="configCopy=$event" @refresh-object="objectsUpdated()" @edit="edit"
                            >
                                <template #actions>
                                    <div class="flex">
                                        <component
                                            :is="ObjectActions" @tag-edit="tagEdit=detailCfg.object.pk" @edit="edit"
                                            :cfg="cfg" :object="detailCfg.object" no-expand type="detail"
                                            class="q-mr-xs"
                                        />
                                        <component :is="ExportComponent" :cfg="cfg" :ids="[detailCfg.object.pk]" :object="detailCfg.object" />
                                    </div>

                                </template>
                            </component>
                        </q-card-section>
                    </template>
                </q-card>
            </q-dialog>

            <q-dialog :modelValue="batchEditForm !== null" persistent>
                <q-card :style="editDialogWidth">
                    <dialog-header :close-button="false">
                        Batch edit {{queryIds.length}} records
                        <template #right>
                            <q-btn icon="sym_o_close" flat round @click="batchEditForm=null"></q-btn>
                        </template>
                    </dialog-header>
                    <q-card-section>
                        <batch-edit-form
                            :url="cfg.urls.batchEdit" :pks="queryIds" :form="batchEditForm"
                            @success="batchEditForm=null; objectsUpdated();"
                        ></batch-edit-form>
                    </q-card-section>
                </q-card>
            </q-dialog>

            <q-dialog v-bind="browseCfg.editDialogAttrs" :modelValue="editCfg !== null" persistent :full-width="cfg.wideEdit">
                <q-card :style="editDialogWidth">
                    <dialog-header :close-button="false">
                        {{ editCfg.objectId ? `Edit ${editCfg.objectLabel}` : `Create new ${editCfg.modelName}`}}
                        <template #right>
                            <q-btn icon="sym_o_close" flat round @click="editCfg=null"></q-btn>
                        </template>
                    </dialog-header>
                    <q-card-section>
                        <component
                            :is="EditComponent" v-bind="editCfg" @success="editSuccess()" no-success
                        />
                    </q-card-section>
                </q-card>
            </q-dialog>

            <tag-edit-dialog
                @hide="tagEdit=null" persistent :model-value="tagEdit !== null"
                :model="cfg.model" :pk="tagEdit" @update:tags="objectsUpdated()"
            />

        </template>
        <template #left>
            <div class="browse-left-col">
                <prefilter-select
                    :cfg="cfg"
                    v-model="prefiltersModel"
                    :prefilters-options="prefiltersOptions"
                    v-model:custom-filters="customFilterList"
                    :filters="stdFilters"
                    @filters-changed="filtersChanged"
                    :browse-cfg="browseCfg"
                />

                <filter-component
                    ref="filtersComp"
                    :cfg="cfg"
                    :filters="stdFilters"
                    :filter-list="filterList"
                    :sortFilter="sortBy"
                    :sortOrder="sortOrder"
                    @sort="sort"
                    @filters-changed="filtersChanged"
                    :filter-select="browseCfg.filterSearch()"
                >
                    <template #appendFilters="props" v-if="AppendFilters">
                        <component :is="AppendFilters" v-bind="props" />
                    </template>
                    <template #afterFilters="props" v-if="AfterFiltersComponent">
                        <component :is="AfterFiltersComponent" v-bind="props" />
                    </template>
                </filter-component>

                <slot>
                    <component @add-filter="addFilter" :is="UnderFilters" :cfg="cfg" :filters="filters" v-if="UnderFilters" />
                </slot>
            </div>
        </template>
    </screenx-template>
</template>

<style>

    #browse-pagination.pagination button{
        min-width: inherit !important;
        padding: 4px 16px !important;
    }

    .on-page input.q-field__input{
        min-width: inherit !important;
    }

</style>

<style scoped>

    #top-nav{
        position: sticky;
        z-index: 100;
        background-color: var(--sx-light-gray);
        border-bottom: solid var(--sx-gray) 1px;
    }

    #objects{
        justify-content: space-evenly;
        align-items: stretch;
        margin: 1rem;
    }

    .object-row{
        margin-top: 10px;
    }

    .on-page{
        min-width: 60px;
    }
</style>

<script>
    import {ref, watch, toRefs, provide, inject, computed, onMounted} from "vue";
    import { date, Cookies } from 'quasar'

    import axios from "axios";
    import {getInstance as getBrowse} from "../config/browse.js";
    import BatchEditForm from "./forms/BatchEditForm.vue";
    import {encodeHash, browse} from "./browse/composables/browse.js";
    import FilterComponent from "./browse/Filters.vue"
    import DialogHeader from "./DialogHeader.vue"
    import TagEditDialog from "./TagEditDialog.vue";
    import {browsePrefilters, removablePrefilters} from "./browse/composables/prefilters.js";
    import HoverDropdown from "./HoverDropdown.vue";
    import {hasKey, urls} from "../utils.js";
    import StatisticComponent from "./browse/StatisticComponent.vue";
    import CustomFilters from "./CustomFilters.vue";
    import PrefilterSelect from './browse/PrefilterSelect.vue'
    import main from "./browse/composables/main.js";
    import {useFilterList} from "./browse/composables/filterList.js";
    import {getHookMap} from "../components/browse/utils.js";

    export default {
        components: {
            FilterComponent,
            BatchEditForm,
            DialogHeader,
            HoverDropdown,
            TagEditDialog,
            CustomFilters,
            PrefilterSelect,
        },
        props: {
            cfg: Object,
            actionsLinks: Array,
            addRedirect: Boolean,
            noHash: {
                type: Boolean,
                default: false,
            },
            embedded: {
                type: Boolean,
                default: false,
            },
            browseObject: Object,
            // BaseTemplate: Object,
            // module: Object,
        },
        setup(props){
          const {cfg, module: mdl, actionsLinks, noHash, browseObject} = toRefs(props);
          provide("browseCfg", cfg);
            const table = ref(cfg.value.table.default);
            const {
                page, onPage, recFirst, recLast, pages, idsPage, setIds, getQueryIds,
                queryIds, sortMap, sortOrder, filters, records, ids
            } = browse();
            const {filterList, customFilterList, load: loadFilters} = useFilterList(cfg);
            onPage.value = cfg.value.onPage;
            sortOrder.value = cfg.value.latestFirst;
            const browseSettings = ref(cfg.value.settings || {});
            const pfs = cfg.value.prefilters || [];
            if(browseSettings.value.prefilters){
                const activeInit = new Set(browseSettings.value.prefilters);
                for(const pf of pfs){
                    pf.active = activeInit.has(pf.label);
                }
            }
            const prefilters = ref(pfs);

            watch(browseSettings, async function(val){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("settings", JSON.stringify(val));
                fd.set("key", `browse.${cfg.value.appNamespace}`);
                axios.post(await urls("settings"), fd);
            }, {deep: true});

            const {activePrefilters, prefiltersModel, prefiltersOptions} = removablePrefilters(prefilters);
            const {filtersChanged: _filtersChanged, evalPrefilters, stdFilters} = browsePrefilters(activePrefilters, filters, cfg, getQueryIds);
            watch(activePrefilters, function(){
                const active = activePrefilters.value.map(x=>x.label);
                browseSettings.value.prefilters = active;
            });

            const sortBy = ref(null); // filter that is used for sorting, must contain 'sortMap' key

            // const bcfg = getBrowse(cfg.value);
            // console.log(bcfg);
            const RowComponent = browseObject.value.getComponent('row');
            const BrowseActions = browseObject.value.getComponent('actions');
            const ObjectActions = browseObject.value.getComponent('objectActions');
            const ExportComponent = browseObject.value.getComponent('export');
            const DetailComponent = browseObject.value.getComponent('detail');
            const EditComponent = browseObject.value.getComponent('edit');
            const TopLeftComponent = browseObject.value.getComponent('topLeft');
            const TopRightComponent = browseObject.value.getComponent('topRight');
            const AfterFiltersComponent = browseObject.value.getComponent('afterFilters');
            const StatisticComponent =  browseObject.value.getComponent('statistics');
            const UnderFilters = browseObject.value.getComponent('underFilters');
            const AppendFilters = browseObject.value.getComponent('appendFilters');

            const tableCells = {};
            const hookComps = getHookMap(cfg.value, "browseTable");
            for(const h of cfg.value.hooks.browseTable){
                tableCells[h.name] = hookComps[h.component];
            }
            for(const f of cfg.value.table.fields){
                if(f.component){
                    tableCells[f.name] = browseObject.value.getTableCol(f.component);
                }
            }

            const statsEnabled = ref(cfg.value.statEnabled);
            const statsOn = ref(false);

            async function onPageNV(val){
                val = parseInt(val);
                if(val && val > 0){
                    onPage.value = val;
                }
            }

            const onPageChoices = ref([...cfg.value.onPageChoices]);

            function onPageFilter(val, update){
                if(val == ""){
                    onPageChoices.value = cfg.value.onPageChoices;
                }
                else{
                    onPageChoices.value = [];
                }
                update();
            }

            const filtersComp = ref(null);


            const hasFilters = computed(function(){
                return filters.value.filter(f=>hasKey(f,'id')).length > 0;
            });

            const browseMain = main(
                cfg, idsPage, queryIds, setIds, getQueryIds,
                sortBy, sortMap, sortOrder, eh, filtersChanged, evalPrefilters,
                filtersComp, actionsLinks, prefiltersOptions, browseObject.value, page, onPage,
                filterList, customFilterList
            );

            const hashValue = ref("");
            const detailId = computed(function(){
                if(browseMain.detailCfg.value && browseMain.configCopy.value){
                    return browseMain.detailCfg.value.object.pk;
                }
                return null;
            });
            function eh(){
                if(!noHash.value){
                    hashValue.value = encodeHash(filters.value, sortBy.value, sortOrder.value, page.value, onPage.value, detailId.value);
                }
            }
            async function filtersChanged(f){
                await _filtersChanged(f);
                eh();
            }
            watch([page, onPage, detailId], eh);

            onMounted(async () => {
                await Promise.all([loadFilters(), browseMain.loadIds()]);
                browseMain.filtersLoaded();
            });

            const tableColsHooks = computed(function(){
                const ret = [...browseMain.tableCols.value];
                for(const h of cfg.value.hooks.browseTable){
                    const col = {
                        name: h.name, label: h.label, component: h.compoennt,
                        align: h.align || "left"
                    };
                    if(h.after){
                        // if(h.after === true){

                        // }
                        const idx = ret.findIndex(i=>i.name == h.after);
                        if(idx >= 0){
                            ret.splice(idx + 1, 0, col);
                        }
                        else{
                            ret.push(col)
                        }

                    }
                    else{
                        ret.push(col);
                    }
                }
                return ret;
            });

            const headerHeight = ref(0);

            const getHeader = new Promise(function(resolve, reject){
                let c = 0;
                const i = setInterval(function(){
                    const header = document.getElementsByTagName("header");
                    c++;
                    if(header.length){
                        clearInterval(i);
                        resolve(header[0])
                    }
                    if(c > 50){
                        clearInterval(i);
                        reject(null);
                    }
                }, 50);
            });
            getHeader.then(function(header){
                headerHeight.value = header.clientHeight;
            });

            // const tileHooks = getHooksProps(cfg.value, "browseTile");
            // const tileHooks = getHooks(cfg.value, "browseTile");

            return {
                page, onPage, recFirst, recLast, pages, idsPage, setIds, getQueryIds,
                queryIds, sortMap, sortOrder, records, headerHeight,
                filtersChanged, prefiltersModel, prefiltersOptions,
                sortBy, eh, hashValue, table, RowComponent, ObjectActions, ExportComponent, BrowseActions,
                TopLeftComponent, TopRightComponent, AfterFiltersComponent, StatisticComponent, UnderFilters,
                browseCfg: browseObject, tableCells, statsOn, statsEnabled, ids,
                DetailComponent, EditComponent, onPageNV, onPageChoices, onPageFilter,
                filtersComp, filters, filterList, customFilterList, hasFilters,
                ...browseMain, tableColsHooks, //, tileHooks
                templateComponents: browseObject.value.getTemplateComponents(), customFilterProps: browseObject.value.customFilterProps,
                AppendFilters, stdFilters,
                user: inject("user"),
            }
        },
    }
</script>

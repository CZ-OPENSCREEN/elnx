<template>
    <!-- <component :is="BaseTemplate"> -->
    <screenx-template>
        <template #page>
            <div id="top-nav" class="flex q-py-sm q-px-md justify-between items-center grid-gap-05">
                <div class="flex grid-gap-025">
                    <div class="sx-view-title">
                        <i class="icon fas fa-circle q-mr-sm text-sx-green"></i>
                        {{ cfg.viewTitle }}
                    </div>
                    <q-btn icon="fa fa-plus" size="md" color="accent" unelevated v-bind="addItemCfg()" v-if="cfg.addObject && cfg.permissions.add">
                        <q-tooltip>Add new</q-tooltip>
                    </q-btn>

                    <hover-dropdown v-if="actions.length || (BrowseActions && !cfg.actionsEmptyHide)" icon="fa fa-bars" color="primary">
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
                        active-color='secondary'
                        :max="pages" 
                        v-model="page"
                        size="0.8rem"
                    />
                    
                    <div>
                        <span class="fw-600 fs-08">{{recFirst + 1}} - {{recLast}}</span> / <span class="sx-badge fw-600 bg-sx-dark-green">{{records}}</span>
                        <q-popup-edit v-model="page" v-slot="scope" auto-save :validate="val=>val>=1 && val<=pages">
                            <q-input
                                type="number" v-model.number="scope.value" @keyup.enter="scope.set"
                                label="Page" min="1" :max="pages" step="1" autofocus
                            />
                        </q-popup-edit>
                    </div>
                </div>
                
                <div class="flex grid-gap-025">
                    <slot name="top-right" :add-filter="addFilter">
                        <component :is="TopRightComponent" v-if="TopRightComponent" :add-filter="addFilter" :cfg="cfg" />
                    </slot>
                    <q-btn
                        :icon="'fas fa-chart-pie'"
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
                        :icon="table ? 'fa fa-th' : 'far fa-list-alt'"
                        color="primary" @click="table = !table; statsOn=false"
                        v-if="cfg.view_switch"
                    >
                        <q-tooltip>Switch table / objects view</q-tooltip>
                    </q-btn>

                    <component :is="ExportComponent" :cfg="cfg" :ids="exportIds"></component>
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
                <statistic-component
                    v-if="statsOn && filterList.length > 0"
                    :activeIds="queryIds"
                    :statFields="statsFields"
                    :cfg="cfg"
                    :ids="ids"
                    :filters="filterList"
                />
            </q-card>
            <template v-if="objectsPage.length">
                <q-table
                    v-if="table"
                    class="q-pa-sm"
                    :rows="objectsPage" :columns="tableCols"
                    :table-header-style="{ backgroundColor: '#444', color: 'white', textTransform: 'uppercase' }"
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
                                class="q-ml-md" size="sm" icon="fa fa-expand-alt" color="primary"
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
                                />
                            </template>
                        </component>
                    </div>
                    
                </template>
            </template>
            
            <q-banner v-else class="sx-hint q-ma-md q-pa-md">
                <div class="flex items-center grid-gap-05 fs-1">
                    <i class="fas fa-info-circle fs-2"></i>
                    <div>There are no <span class="fw-600">{{ cfg.viewTitle.toLowerCase() }}</span> here.</div>
                    
                    <div v-if="cfg.addObject && cfg.permissions.add" class="flex grid-gap-1 items-center">
                        You can start by adding one here
                        <q-btn icon="fa fa-plus" size="md" stretch dense color="sx-dark-green" unelevated v-bind="addItemCfg()" class="q-px-sm fs-08">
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
                                    icon="fa fa-angle-left" flat :disable="idsPage[0] == detailCfg.object.pk"
                                    @click="showDetail(idsPage[idsPage.indexOf(detailCfg.object.pk) - 1], true)"
                                />
                                <q-btn
                                    icon="fa fa-angle-right" flat :disable="idsPage[idsPage.length - 1] == detailCfg.object.pk"
                                    @click="showDetail(idsPage[idsPage.indexOf(detailCfg.object.pk) + 1], true)"
                                />
                            </template>
                        </dialog-header>
                        <q-card-section>
                            <component :is="DetailComponent" v-bind="detailCfg" :cfg="cfg" :config="configCopy" @update:config="configCopy=$event">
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
                <q-card style="min-width: 800px;">
                    <dialog-header :close-button="false">
                        Batch edit {{queryIds.length}} records
                        <template #right>
                            <q-btn icon="fa fa-times" flat round @click="batchEditForm=null"></q-btn>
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

            <q-dialog :modelValue="editCfg !== null" persistent>
                <q-card style="min-width: 450px; max-width: unset;">
                    <dialog-header :close-button="false">
                        {{ editCfg.objectId ? `Edit ${editCfg.objectLabel}` : `Create new ${editCfg.modelName}`}}
                        <template #right>
                            <q-btn icon="fa fa-times" flat round @click="editCfg=null"></q-btn>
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
            <q-select
                class="q-pa-sm"
                multiple
                :options="prefilterCustomOptions"
                :modelValue="prefiltersModel"
                @update:modelValue="solvePrefilterCustomOption($event)"
                use-chips
                options-selected-class="text-accent"
                v-if="prefiltersOptions.length"
                label="Prefilters and custom filters"
                ref="prefRef"
            >
                <template v-slot:option="scope">
                    <q-item v-bind="scope.itemProps" v-if="scope.opt.group">{{scope.opt.group}}</q-item>
                    <q-item v-bind="scope.itemProps" v-else-if="scope.opt.label">{{scope.opt.label}}</q-item>
                    <q-item v-bind="scope.itemProps" v-else-if="scope.opt.name">
                        <q-item-section>
                          <q-item-label v-html="scope.opt.name" />
                        </q-item-section>
                        <q-item-section side>
                            <q-btn icon="fa fa-trash" flat size="sm" v-on:click.stop="deleteCustomFilter(scope.opt);" />
                        </q-item-section>
                    </q-item>
                </template>

                <template v-slot:after v-if="filters.filter((f)=>hasKey(f,'id')).length">
                    <q-btn icon="far fa-save" flat @click="saveCustomFilterPrompt = true;">
                        <q-tooltip>
                          Save current set of filters as custom filter
                        </q-tooltip>
                    </q-btn>
                    <q-dialog v-model="saveCustomFilterPrompt" persistent>
                      <q-card style="min-width: 350px">
                        <q-card-section>
                          <div class="text-h6">Custom filter</div>
                        </q-card-section>

                        <q-card-section class="q-pt-none">
                          <q-select
                              dense use-input autofocus clearable
                              option-label="name"
                              new-value-mode="add-unique"
                              :options="customFilterList.map((f)=>f.name)"
                              v-model="customFilterName"
                          />
                        </q-card-section>

                        <q-card-actions align="right" class="text-primary">
                          <q-btn flat label="Cancel" v-close-popup />
                          <q-btn flat
                                 :label="`${customFilterName && customFilterList.map((f)=>f.name).includes(customFilterName)?'Update':'Add'} filter`"
                                 @click="saveCustomFilter()"
                                 :disable="customFilterName == null"
                                 v-close-popup
                          />
                        </q-card-actions>
                      </q-card>
                    </q-dialog>
                </template>
            </q-select>


            <filter-component
                ref="filtersComp"
                :cfg="cfg"
                :sortFilter="sortBy"
                :sortOrder="sortOrder"
                @sort="sort"
                @filters-changed="filtersChanged"
                @loaded:filters="filtersLoaded"
                :filter-select="browseCfg.filterSearch()"
            >
            </filter-component>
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
        top: 2.5rem;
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
    import {ref, watch, toRefs, provide, computed} from "vue";
    import { date, Cookies } from 'quasar'

    import axios from "axios";
    // import browseCfg from "/config/browse";
    import {getInstance as getBrowse} from "../config/browse";
    import BatchEditForm from "./forms/BatchEditForm";
    import {decodeHash, encodeHash, browse, fp2idlist} from "./browse/composables/browse";
    import {idFilterSortMap} from "./browse/utils";
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import FilterComponent from "./browse/Filters"
    import DialogHeader from "./DialogHeader"
    // import EditObject from "./forms/EditObject";
    import TagEditDialog from "./TagEditDialog";
    import {browsePrefilters, removablePrefilters} from "./browse/composables/prefilters";
    import HoverDropdown from "./HoverDropdown";
    import initData from "../initData";
    import {getSortmap} from "./browse/composables/browseComponent";
    import {hasKey, urls} from "../utils";
    import StatisticComponent from "./browse/StatisticComponent";

    export default {
        components: {
            // ScreenxTemplate,
            FilterComponent,
            BatchEditForm,
            // EditObject,
            DialogHeader,
            HoverDropdown,
            TagEditDialog,
            StatisticComponent
        },
        props: ["cfg", "actionsLinks", "addRedirect", "BaseTemplate", "module"],
        setup(props){
            const {cfg, module: mdl} = toRefs(props);
            provide("browseCfg", cfg);
            const table = ref(cfg.value.table.default);
            const {
                page, onPage, recFirst, recLast, pages, idsPage, setIds, getQueryIds,
                queryIds, sortMap, sortOrder, filters, records, ids
            } = browse();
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
                // axios.post(await urls(`${cfg.value.appNamespace}:save-settings`), fd);
                axios.post(await urls("settings"), fd);
            }, {deep: true});

            const {activePrefilters, prefiltersModel, prefiltersOptions} = removablePrefilters(prefilters);
            const {filtersChanged: _filtersChanged} = browsePrefilters(activePrefilters, filters, cfg, getQueryIds);
            watch(activePrefilters, function(){
                const active = activePrefilters.value.map(x=>x.label);
                browseSettings.value.prefilters = active;
            });

            const sortBy = ref(null); // filter that is used for sorting, must contain 'sortMap' key

            const hashValue = ref("");

            function eh(){
                hashValue.value = encodeHash(filters.value, sortBy.value, sortOrder.value, page.value, onPage.value);
            }

            async function filtersChanged(f){
                await _filtersChanged(f);
                eh();
            }

            const filterList = ref([]);
            const customFilterList = ref([]);

            watch(page, eh);
            watch(onPage, eh);

            const bcfg = getBrowse(cfg.value);
            const RowComponent = bcfg.getComponent('row');
            const BrowseActions = bcfg.getComponent('actions');
            const ObjectActions = bcfg.getComponent('objectActions');
            const ExportComponent = bcfg.getComponent('export');
            const DetailComponent = bcfg.getComponent('detail');
            const EditComponent = bcfg.getComponent('edit');
            const TopLeftComponent = bcfg.getComponent('topLeft');
            const TopRightComponent = bcfg.getComponent('topRight');

            const tableCells = {};
            for(const f of cfg.value.table.fields){
                if(f.component){
                    tableCells[f.name] = bcfg.getTableCol(f.component);
                }
            }

            const statsEnabled = ref(cfg.value.statFields.length>0);
            const statsOn = ref(false);

            const statsFields = ref(cfg.value.statFields);
            //const fs = new Set(cfg.value.statFields.map(obj => obj.filter));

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

            const filterMap = computed(() => {
                const res = {};
                for(const f of filterList.value){
                    res[f.name] = f;
                }
                return res;
            });

            const filtersComp = ref(null);

            const prefilterCustomOptions = computed(
                () => {
                    const ret = [];
                    if (prefiltersOptions.value.length) {
                        ret.push({group: 'Prefilters', disable: true}, ...prefiltersOptions.value);
                    }
                    if (customFilterList.value.length) {
                        ret.push({group: 'Custom filters', disable: true}, ...customFilterList.value);
                    }
                    return ret;
                }
            );

            function addFilter(name, value=null, bool="and"){
                filtersComp.value.addFilter({
                    ...filterMap.value[name],
                    value: value,
                    bool: bool
                });
            };

            const prefRef = ref(null);
            function useCustomFilter(customFilter) {
                for (const f of customFilter.filters) {
                    addFilter(f.name, f.value, f.bool);
                }
            }

            const saveCustomFilterPrompt = ref(false);
            const customFilterName = ref(null);

            async function saveCustomFilter() {
                const fs = [];
                for (const f of filters.value.filter((x)=>hasKey(x,"id"))) {
                    let {bfp, ...filter} = f;
                    fs.push(filter);
                }
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("name", customFilterName.value);
                fd.set("filters", JSON.stringify(fs));
                const d = (await axios.post('saveCustomFilter', fd)).data;
                if (d.created) {
                    d.filter.filters = JSON.parse(d.filter.filters);
                    customFilterList.value.push(d.filter);
                } else if (!d.created) {
                    const filter = customFilterList.value.filter(x=>x.name==d.filter.name)[0];
                    filter.filters = JSON.parse(d.filter.filters);
                }
                else {
                    alert("Not saved");
                }

            };

            async function deleteCustomFilter(filter) {
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("name", filter.name);
                const d = (await axios.post('deleteCustomFilter', fd)).data;
                if (d.deleted) {
                    customFilterList.value.splice(customFilterList.value.indexOf(filter), 1);
                } else {
                    alert("Not deleted");
                }
            }

            function solvePrefilterCustomOption(array) {
                const prefSel = [];
                for (const value of array) {
                    if (hasKey(value, "value") && hasKey(value.value, "active")) {
                        prefSel.push(value);
                    } else {
                        useCustomFilter(value);
                    }
                }
                prefiltersModel.value = prefSel;
                prefRef.value.hidePopup();
            }

            return {
                page, onPage, recFirst, recLast, pages, idsPage, setIds, getQueryIds,
                queryIds, sortMap, sortOrder, filters, records,
                filtersChanged, prefiltersModel, prefiltersOptions,
                sortBy, eh, hashValue, table, RowComponent, ObjectActions, ExportComponent, BrowseActions,
                TopLeftComponent, TopRightComponent,
                browseCfg: bcfg, tableCells, statsOn, statsEnabled, ids, statsFields,
                objectsPage: ref([]), labels: ref({}), detailCfg: ref(null), detailDialog: ref(false),
                batchEditForm: ref(null), editCfg: ref(null), config: ref({}), init: ref(false),
                filter2sortable: ref({}), filterList, tagEdit: ref(null),
                DetailComponent, EditComponent, configCopy: ref(null), onPageNV, onPageChoices, onPageFilter,
                useCustomFilter, customFilterList, prefRef, saveCustomFilterPrompt, saveCustomFilter, deleteCustomFilter, customFilterName,
                addFilter, filterMap, filtersComp, solvePrefilterCustomOption, hasKey, prefilterCustomOptions
            }
        },
        methods: {
            /*formatedDate(date_str){
                return date.formatDate(date_str, 'DD-MM-YYYY')
            },*/
            addItemCfg(){
                if(this.cfg.addRedirect){
                    return {
                        type: "a",
                        href: this.cfg.urls.add,
                    }
                }
                else{
                    return {
                        clickable: true,
                        onClick: ()=>{
                            this.edit();
                        }
                    }
                }
            },
            async loadIds(){
                const res = (await axios.get(this.cfg.urls.idlist)).data;
                if(res.ids){
                    this.setIds(res.ids);
                }
                else{
                    this.setIds(fp2idlist(res.fp, res.from));
                }
            },
            async getObjectsPage(){
                this.$q.loading.show();

                // we gotta be sure we still work with the same numbers (since the array is reactive and all)
                const idsPage = [...this.idsPage];
                const params = {
                    params: {
                        ids: idsPage,
                        field_labels: 1,
                    }
                };
                const include = this.cfg.include;
                if(include.length){
                    params.params.include = include;
                }
                const exclude = this.cfg.exclude;
                if(exclude.length){
                    params.params.exclude = exclude;
                }
                if(idsPage.length){
                    const req = (await axios.get(this.cfg.urls.getObjects, params)).data;
                    this.objectsPage = req.results;
                    if(req.labels){
                        this.labels = req.labels;
                    }
                } else {
                    this.objectsPage = [];
                }
                
                this.$q.loading.hide();
                this.init = true;
            },
            
            sort(filter, order=false, refresh=true){
                if(filter && filter.sortMap){
                    this.sortBy = filter;
                    this.sortMap = filter.sortMap;
                    this.sortOrder = order;
                }
                else{
                    this.sortBy = null;
                    this.sortMap = null;
                    this.sortOrder = true;
                }
                if(refresh){
                    this.refreshPage();
                }
            },
            async refreshPage(){
                this.eh();
                await this.getQueryIds();
            },
            exportIds(){
                return [...this.queryIds]; 
            },
            showDetail(pk, keepCfg=false){
                this.detailDialog = true;
                if(!keepCfg){
                    this.detailCfg = null;
                }
                if(this.configCopy === null){
                    this.configCopy = {...this.config};
                }
                this._showDetail(pk);
            },
            async _showDetail(pk){
                this.detailCfg = await initData(this.cfg.urls.detail.replace("0000", pk));
            },
            async edit(pk=null, cfg=null){
                if(cfg){
                    this.editCfg = cfg;    
                }
                else{
                    const url = pk ? this.cfg.urls.edit.replace("0000", pk) : this.cfg.urls.add;
                    this.editCfg = await initData(url);
                }
            },
            async editSuccess(){
                this.$q.notify({
                    message: (
                        this.editObject ? `Object ${this.editObject._label} successfully edited`
                        : "Object successfully added"
                    ),
                    type: "positive",
                });
                if(this.editCfg.objectId){
                    this.objectsUpdated();
                }
                else{
                    await this.loadIds();
                    this.recomputeFilters();
                    this.filtersChanged(this.filtersComp.filters);
                    this.refreshPage();
                }
                this.editCfg = null;
            },
            async openBatchEdit(){
                this.batchEditForm = (await axios.get(this.cfg.urls.batchEdit)).data.form;
            },
            async recomputeFilters(){
                const filters = [];
                for(const f of this.filtersComp.filters){
                    filters.push({
                        name: f.name,
                        bool: f.bool,
                        value: f.value,
                    });
                }

                const res = await axios.get(this.cfg.urls.getFilters, {
                    params: {
                        action: "filter",
                        filters: JSON.stringify(filters),
                    }
                });

                let sfIdx = null;
                if(this.filtersComp.sortFilter){
                    sfIdx = this.filtersComp.filters.indexOf(this.filtersComp.sortFilter);
                }
                this.filtersComp.filters = [];
                for(const filter of res.data.filters){
                    this.filtersComp.addFilter(filter);
                }
                if(sfIdx && sfIdx >= 0){
                    await this.filtersComp.sortByIndex(
                        sfIdx,
                        this.filtersComp.sortOrder,
                        false
                    );
                }

            },
            async filtersLoaded(filters, customFilters){
                const dh = decodeHash();
                this.filterList = filters;
                this.customFilterList = customFilters;
                await this.idsPromise;
                if(dh.filters.length || dh.page){
                    const res = await axios.get(this.cfg.urls.getFilters, {
                        params: {
                            action: "filter",
                            filters: JSON.stringify(dh.filters),
                        }
                    });
                    const filters = res.data.filters;
                    await this.$nextTick();
                    for(let i=0; i<dh.filters.length; i++){
                        const dhf = dh.filters[i]
                        const filter = filters[i];
                        filter.bool = dhf.bool;
                        if(filter.type == "id"){
                            const sm = idFilterSortMap(filter);
                            if(sm){
                                filter.sortMap = sm;
                                filter.sortable = true;   
                            }
                        }
                        this.filtersComp.addFilter(filter);
                    }
                    if(dh.sortBy.index !== null){
                        await this.filtersComp.sortByIndex(
                            dh.sortBy.index,
                            dh.sortBy.order,
                            false
                        );
                    }

                    if(dh.page){
                        const page = parseInt(dh.page);
                        if(page && page > 0){
                            this.page = page;
                        }
                    }
                    if(dh.onPage){
                        const onPage = parseInt(dh.onPage);
                        if(this.cfg.onPageChoices.indexOf(onPage) > -1){
                            this.onPage = onPage;
                        }
                    }

                    this.filtersChanged(this.filtersComp.filters);
                    // this.refreshPage();
                }
                else{
                    await this.filtersChanged([]);
                }
            },
            async onRequest({pagination}){
                const {sortBy: sb, descending: desc} = pagination;
                this.sortOrder = desc;
                if(!sb){
                    this.sortMap = null;
                }
                else if(sb != this.sortBy){
                    this.$q.loading.show({
                        delay: 200,
                    });
                    this.sortMap = await getSortmap(this.cfg, sb);
                    this.$q.loading.hide();
                }
                this.sortBy = sb;
                this.refreshPage();
            },
            objectsUpdated(){
                this.getObjectsPage();
                if(this.detailCfg){
                    this._showDetail(this.detailCfg.object.pk);
                }
            }
        },
        computed: {
            colComponentAttrs(){
                const res = {};
                for(const f of this.cfg.table.fields){
                    if(f.componentAttrs){
                        res[f.name] = f.componentAttrs
                    }
                }
                return res;
            },
            tableCols(){
                const field2style = {
                    "name": "max-width: 250px; white-space: pre-wrap; word-break: break-word;",
                    "project": "max-width: 250px; white-space: pre-wrap; word-break: break-word;",
                    "description": "max-width: 250px; white-space: pre-wrap; word-break: break-word;",
                    "label": "max-width: 250px; white-space: pre-wrap; word-break: break-word;",
                };

                const res = [
                    this.cfg.table.idCol,
                ];
                for(const f of this.cfg.table.fields){
                    let label = f, name, filter;
                    let key = f;

                    if(label.constructor === String){
                        name = label;
                    }
                    else if(label.constructor === Array){
                        name = label.join("/");
                        label = label.join("/");
                        key = label[0];
                    }
                    else{
                        name = label.name;
                        label = label.label;
                        key = name;
                    }

                    if(hasKey(this.filterMap, name)){
                        filter = this.filterMap[key];
                    }
                    const col = {
                        name, field: name, 
                        label: label ? label : (filter ? filter.label : name),
                        align: "left", sortable: filter && filter.sortable,
                        style: field2style[name],
                    };

                    if (f.tooltip) {
                        col.tooltip = f.tooltip;
                    }

                    if(filter && filter.type == "date"){
                        col.format = function(val){
                            if(val){
                                return date.formatDate(val, 'DD-MM-YYYY');
                            }
                            return "";
                        }
                    }
                    res.push(col);
                }


                const pos = this.cfg.table.actionsPosition ? 'unshift' : 'push';
                res[pos]({
                    label: "",
                    name: "actions",
                    field: "action",
                });

                return res;
            },
            actions(){
                const res = [];
                if(this.cfg.permissions.change && this.cfg.batchEdit){
                    res.push({
                        icon: "fa fa-edit",
                        label: "Batch edit",
                        itemCfg: {
                            onClick: ()=>{
                                this.openBatchEdit();
                            },
                            clickable: true
                        }
                    });
                }

                for(const [label, href, icon] of this.actionsLinks){
                    res.push({
                        label, icon,
                        itemCfg: {
                            type: "a",
                            clickable: true,
                            href
                        }
                    })
                }

                return res

            }
        },
        watch: {
            idsPage(nu, old){
                let change = false;
                if(nu.length != old.length){
                    change = true;
                }
                else{
                    for(let i=0; i<nu.length; i++){
                        if(nu[i] != old[i]){
                            change = true;
                            break;
                        }
                    }
                }
                if(change){
                    this.getObjectsPage();
                }
            }
        },
        mounted(){
            // const dh = decodeHash();
            this.idsPromise = this.loadIds();
            window.addEventListener("beforeunload", (evt)=>{
                if(this.batchEditForm || this.editCfg){
                    evt.preventDefault();
                    evt.returnValue = "";
                }
            });
        }
    }

    
</script>
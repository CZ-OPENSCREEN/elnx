import {ref, nextTick, computed, watch, onMounted} from "vue";
import {Loading, Notify, date, Screen} from "quasar";
import axios from "axios";
import initData from "@screenx/core/initData.js";
import {hasKey} from "@screenx/core/utils.js";

import {idFilterSortMap} from "../utils.js";
import customFilters from "./customFilters.js";
import {decodeHash, fp2idlist} from "./browse.js";
import {getSortmap} from "./browseComponent.js";
import settings from "/config/settings.js";

export default function(
    cfg, idsPage, queryIds, setIds, getQueryIds,
    sortBy, sortMap, sortOrder, eh,
    filtersChanged, evalPrefilters, filtersComp, actionsLinks,
    prefiltersOptions, browseCfg, page, onPage
){
    const labels = ref({});
    const init = ref(false);
    const objectsPage = ref([])
    const detailCfg = ref(null);
    const detailDialog =  ref(false);
    const batchEditForm = ref(null);
    const editCfg = ref(null);
    const config = ref({});
    const filter2sortable = ref({});
    const tagEdit = ref(null);
    const configCopy = ref(null);
    const filterList = ref([]);
    const customFilterList = ref([]);
    let idsPromise;

    const filterMap = computed(() => {
        const res = {};
        for(const f of filterList.value){
            res[f.name] = f;
        }
        return res;
    });

    function addFilter(name, value=null, bool="and"){
        filtersComp.value.addFilter({
            ...filterMap.value[name],
            value: value,
            bool: bool
        });
    };

    function addItemCfg(){
        if(cfg.value.addRedirect){
            return {
                type: "a",
                href: cfg.value.urls.add,
            }
        }
        else{
            return {
                clickable: true,
                onClick: ()=>{
                    edit();
                }
            }
        }
    }

    async function loadIds(){
        const res = (await axios.get(cfg.value.urls.idlist)).data;
        if(res.ids){
            setIds(res.ids);
        }
        else{
            setIds(fp2idlist(res.fp, res.from));
        }
    }

    async function getObjectsPage(){
        Loading.show(settings.loading || null);

        try {
            // we gotta be sure we still work with the same numbers (since the array is reactive and all)
            const ids = [...idsPage.value];
            const params = {
                params: {
                    ids,
                    field_labels: 1,
                }
            };
            const include = cfg.value.include;
            if(include.length){
                params.params.include = include;
            }
            const exclude = cfg.value.exclude;
            if(exclude.length){
                params.params.exclude = exclude;
            }
            if(ids.length){
                const req = (await axios.get(cfg.value.urls.getObjects, params)).data;
                objectsPage.value = req.results;
                if(req.labels){
                    labels.value = req.labels;
                }
            } else {
                objectsPage.value = [];
            }
        } catch (e) {
            Notify.create({message: `Sorry, page load failed: ${e}`,
                           type: "negative"})
        } finally {
            init.value = true;
            Loading.hide();
        }
    }

    function sort(filter, order=false, refresh=true){
        if(filter && filter.sortMap){
            sortBy.value = filter;
            sortMap.value = filter.sortMap;
            sortOrder.value = order;
        }
        else{
            sortBy.value = null;
            sortMap.value = null;
            sortOrder.value = true;
        }
        if(refresh){
            refreshPage();
        }
    }

    async function refreshPage(){
        eh();
        await getQueryIds();
    }

    function exportIds(){
        return [...queryIds.value]; 
    }

    function showDetail(pk, keepCfg=false){
        detailDialog.value = true;
        if(!keepCfg){
            detailCfg.value = null;
        }
        if(configCopy.value === null){
            configCopy.value = {...config.value};
        }
        _showDetail(pk);
    }

    async function _showDetail(pk){
        detailCfg.value = await initData(cfg.value.urls.detail.replace("0000", pk));
    }

    async function edit(pk=null, ecfg=null){
        if(ecfg){
            editCfg.value = ecfg;    
        }
        else{
            const url = pk ? cfg.value.urls.edit.replace("0000", pk) : cfg.value.urls.add;
            editCfg.value = await initData(url);
        }
    }

    async function editSuccess(){
        Notify.create({
            message: (
                editCfg.value.objectId ? `Object ${editCfg.value.objectLabel} successfully edited`
                : "Object successfully added"
            ),
            type: "positive",
        });
        if(editCfg.value.objectId){
            objectsUpdated();
        }
        else{
            await loadIds();
            await recomputeFilters();
            await evalPrefilters();
            await filtersChanged(filtersComp.value.filters);
            refreshPage();
        }
        editCfg.value = null;
    }

    async function openBatchEdit(){
        batchEditForm.value = (await axios.get(cfg.value.urls.batchEdit)).data.form;
    }

    async function recomputeFilters(){
        const filters = [];
        for(const f of filtersComp.value.filters){
            filters.push({
                name: f.name,
                bool: f.bool,
                value: f.value,
            });
        }

        const res = await axios.get(cfg.value.urls.getFilters, {
            params: {
                action: "filter",
                filters: JSON.stringify(filters),
            }
        });

        let sfIdx = null;
        if(filtersComp.value.sortFilter){
            sfIdx = filtersComp.value.filters.indexOf(filtersComp.value.sortFilter);
        }
        filtersComp.value.filters = [];
        for(const filter of res.data.filters){
            filtersComp.value.addFilter(filter);
        }
        if(sfIdx && sfIdx >= 0){
            await filtersComp.value.sortByIndex(
                sfIdx,
                filtersComp.value.sortOrder,
                false
            );
        }

    }

    async function filtersLoaded(filters, customFilters){
        const dh = decodeHash(showDetail);
        filterList.value = filters;
        customFilterList.value = customFilters;
        await idsPromise;
        if(dh.filters.length || dh.page){
            const res = await axios.get(cfg.value.urls.getFilters, {
                params: {
                    action: "filter",
                    filters: JSON.stringify(dh.filters),
                }
            });
            const filters = res.data.filters;
            await nextTick();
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
                filtersComp.value.addFilter(filter);
            }
            if(dh.sortBy.index !== null){
                await filtersComp.value.sortByIndex(
                    dh.sortBy.index,
                    dh.sortBy.order,
                    false
                );
            }

            if(dh.page){
                const pg = parseInt(dh.page);
                if(pg && pg > 0){
                    page.value = pg;
                }
            }
            if(dh.onPage){
                const onPg = parseInt(dh.onPage);
                if(cfg.value.onPageChoices.indexOf(onPg) > -1){
                    onPage.value = onPg;
                }
            }

            filtersChanged(filtersComp.value.filters);
            // this.refreshPage();
        }
        else{
            await filtersChanged([]);
        }
    }

    async function onRequest({pagination}){
        const {sortBy: sb, descending: desc} = pagination;
        sortOrder.value = desc;
        if(!sb){
            sortMap.value = null;
        }
        else if(sb != sortBy.value){
            Loading.show({
                delay: 200,
            });
            sortMap.value = await getSortmap(cfg.value, sb);
            Loading.hide();
        }
        sortBy.value = sb;
        refreshPage();
    }

    function objectsUpdated(){
        getObjectsPage();
        if(detailCfg.value){
            _showDetail(detailCfg.value.object.pk);
        }
    }

    const colComponentAttrs = computed(function(){
        const res = {};
        for(const f of cfg.value.table.fields){
            if(f.componentAttrs){
                res[f.name] = f.componentAttrs
            }
        }
        return res;
    });

    const tableCols = computed(function(){

        const res = [
            cfg.value.table.idCol,
        ];
        for(const f of cfg.value.table.fields){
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

            if(hasKey(filterMap.value, name)){
                filter = filterMap.value[key];
            }
            const col = {
                name, field: name, 
                label: label ? label : (filter ? filter.label : name),
                align: "left", sortable: filter && filter.sortable,
                style: browseCfg.getTableColStyle(cfg.value.appNamespace, name),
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


        const pos = cfg.value.table.actionsPosition ? 'unshift' : 'push';
        res[pos]({
            label: "",
            name: "actions",
            field: "action",
        });

        return res;
    });

    const actions = computed(function(){
        const res = [];
        if(cfg.value.permissions.change && cfg.value.batchEdit){
            res.push({
                icon: "fa fa-edit",
                label: "Batch edit",
                itemCfg: {
                    onClick: ()=>{
                        openBatchEdit();
                    },
                    clickable: true
                }
            });
        }

        for(const [label, href, icon] of actionsLinks.value){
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

    });

    watch(idsPage, function(nu, old){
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
            getObjectsPage();
        }
    });

    const editDialogWidth = computed(function (){
        if(Screen.width > 1000){
            return {
                "min-width": "800px",
            }
        }
        else{
            return {
                width: "100%",
                "max-width": "inherit",
            }
        }
    });

    onMounted(function(){
        idsPromise = loadIds();
        window.addEventListener("beforeunload", (evt)=>{
            if(batchEditForm.value || editCfg.value){
                evt.preventDefault();
                evt.returnValue = "";
            }
        });

    });

    const {deleteCustomFilter, prefilterCustomOptions} = customFilters(cfg, customFilterList, prefiltersOptions);

    return {
        labels, init, objectsPage, detailCfg, detailDialog, batchEditForm, editCfg, config, filter2sortable, tagEdit, configCopy,
        addItemCfg, loadIds, getObjectsPage, sort, editSuccess, edit, showDetail, exportIds, refreshPage, openBatchEdit,
        filterList, customFilterList, onRequest, filtersLoaded, recomputeFilters, objectsUpdated,
        colComponentAttrs, tableCols, actions, filterMap, addFilter, deleteCustomFilter, prefilterCustomOptions,
        editDialogWidth
    }
}

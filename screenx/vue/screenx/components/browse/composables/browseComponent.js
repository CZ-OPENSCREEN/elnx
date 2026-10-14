import {ref, watch, computed, onMounted} from "vue";
import {Cookies} from "quasar";
import BitSet from "bitset";
import axios from "axios";
import {browse, fp2idlist} from "./browse.js";
import {browsePrefilters} from "./prefilters.js";
import isEqual from "lodash/isEqual"


export async function getSortmap(cfg, name, filter = null){
    const url = cfg.urls.sort.replace("0000", name)
    const response =
        filter == null ? await axios.get(url)
                       : await axios.post(
                             url,
                             { filter },
                             { headers: { "X-CSRFToken": Cookies.get("csrftoken") } }
                         )
    const ids = response.data.sorted
    const sm = {};
    for(let i=0; i<ids.length; i++){
        sm[ids[i]] = i;
    }
    return sm;
}

export function browseComponent(cfg, prefilters, autoInit, allIds, filterList){
    const {
        idsPage,
        filters,
        getQueryIds,
        sortOrder,
        sortMap,
        setIds,
        page,
        pages,
        queryIds,
        ids,
    } = browse();

    const {filtersChanged, stdFilters} = browsePrefilters(prefilters, filters, cfg, getQueryIds, allIds);

    const objectsPage = ref([]);
    // const prefiltersVal = ref([]);
    const sortBy = ref(null);
    const filterMap = computed(() => {
        const fm = {}
        for(const f of (filterList.value ?? [])){
            fm[f.name] = f
        }
        return fm
    })

    watch(idsPage, async (idsPage, old) => {
        if (isEqual(idsPage, old)) {
            return // workaround for the handler being succeptible to loading race conditions
        }
        const ids = [...idsPage];
        if(ids.length){
            const req = (await axios.get(cfg.value.urls.getObjects, {
                params: {
                    ids,
                    include: cfg.value.include || null
                }
            })).data;
            const _resData = req.objects || req.results;
            let resData;
            if(allIds){ // fill in misison objects
                const resMap = new Map();
                for(const r of _resData){
                    resMap.set(r.id || r.pk, r);
                }
                resData = [];
                for(const i of ids){
                    if(resMap.has(i)){
                        resData.push(resMap.get(i));
                    }
                    else{
                        resData.push({id: i, pk: i});
                    }

                }
            }
            else{
                resData = _resData;
            }
            objectsPage.value = resData
        }
        else{
            objectsPage.value = [];
        }
    });

    async function colSort(name){
        if(name == sortBy.value){
            sortOrder.value = !sortOrder.value;
        }
        else{
            sortOrder.value = true;
            // const sm = {};
            // const ids = (await axios.get(cfg.value.urls.sort.replace("0000", name))).data.sorted;
            // for(let i=0; i<ids.length; i++){
            //     sm[ids[i]] = i;
            // }

            sortMap.value = await getSortmap(cfg.value, name);
        }
        sortBy.value = name;
        getQueryIds();
    }

    function filterSort(filter, order=false, refresh=true){
        sortBy.value = filter;
        if(filter){
            sortMap.value = filter.sortMap;
            sortOrder.value = order;
        }
        else{
            sortMap.value = null;
            sortOrder.value = true;
        }
        if(refresh){
            getQueryIds();
        }
    }

    async function init(){
        const res = (
            await axios.get(
                cfg.value.urls.idlist,
                {
                    params: {
                        "all": allIds ? "1" : null,
                    }
                }
            )
        ).data;
        if(res.ids){
            setIds(res.ids);
        }
        else{
            setIds(fp2idlist(res.fp, res.from));
        }
        filtersChanged([]);
    }



    function ids2fp(qids){
        const idset = new Set(qids);
        const fp = new BitSet();
        let idx = 0;
        for(const id of ids.value){
            if(idset.has(id)){
                fp.set(idx, 1);
            }
            idx++;
        }
        return fp;
    }

    onMounted(()=>{
        if(autoInit){
            init();
        }
    });

    return {
        // prefiltersVal,
        sortBy,
        filterMap,
        objectsPage,
        filtersChanged,
        colSort,
        filterSort,
        idsPage,
        filters,
        stdFilters,
        getQueryIds,
        sortOrder,
        sortMap,
        setIds,
        page,
        pages,
        queryIds,
        selection: ref([]),
        init,
        ids2fp,
    };
}

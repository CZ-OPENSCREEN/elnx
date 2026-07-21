import {ref, onMounted} from "vue";
import axios from "axios";
import {keySort} from "@screenx/core/utils.js";

/**
 * Loads the filter catalog (filterList) and custom filters from the backend.
 * @param {import('vue').Ref<Object>} cfg
 * @param {import('vue').Ref<any[]> | null} localFilters */
export function useFilterList(cfg, localFilters = null) {
    const filterList = ref([])
    const customFilterList = ref([])
    let loadPromise = null

    async function load() {
        if (loadPromise) {
            return loadPromise
        }
        loadPromise = (async () => {
            const allFilters = (await axios.get(cfg.value.urls.getFilters)).data
            const res = allFilters.filters

            customFilterList.value = [...allFilters.custom_filters]

            res.push(... localFilters?.value ?? [])
            res.sort(keySort(f => f.label))
            filterList.value = res
        })()
        return loadPromise
    }

    onMounted(load);

    return {
        filterList, customFilterList, load,
    }
}

let filterIdCounter = 0

/**
 * @param {import('vue').Ref<Array>} filters
 * @param {Object} opt
 */
export function addFilter(filters, opt) {
    if (opt.type == 'filter') {
        opt = getFulltext(opt.value.value)
    }
    const filter = {
        bfp: null,
        bool: "and",
        id: `filter-${filterIdCounter++}`,
    }
    for(const key of Object.keys(opt)){
        filter[key] = opt[key]
    }
    filters.value.push(filter)
    return filter
}

export function getFulltext(val){
    return {
        name: "filter",
        label: "Fulltext filter",
        type: "str",
        sortable: false,
        value: {
            value: val,
        },
        filterProps: {
            noMode: true,
        }
    }
}


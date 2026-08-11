import axios from "axios";
import qs from "qs";
import BitSet from "bitset";

import {Cookies} from "quasar";
import {watch, ref, computed} from "vue";


export function browsePrefilters(prefilters, filters, cfg, getQueryIds, allIds=false){
    const prefiltersVal = ref([]);

    async function evalPrefilters(){
        const pf = [];
        if(prefilters && prefilters.value.length){
            const data = {
                csrfmiddlewaretoken: Cookies.get("csrftoken"),
                action: "filter",
                filters: JSON.stringify(prefilters.value),
            };
            if(allIds){
                data.all = "1";
            }
            const res = await axios.post(
                cfg.value.urls.getFilters,
                qs.stringify(data),
            );
            // params: {
            // }
            for(const f of res.data.filters){
                pf.push({
                    bfp: new BitSet(f.bfp),
                    bool: "and"
                });
            }
        }
        prefiltersVal.value = pf;
    }

    const stdFilters = ref([]);

    async function filtersChanged(fs){
        // i.e. init
        if(prefilters && prefilters.value.length && !prefiltersVal.value.length){
            await evalPrefilters();
        }

        stdFilters.value = fs;
        filters.value = [...fs, ...prefiltersVal.value];
        await getQueryIds();
    }

    watch(prefilters, async function(){
        await evalPrefilters();
        filtersChanged(stdFilters.value);
    });

    return {
        filtersChanged, evalPrefilters, stdFilters
    }
}


export function removablePrefilters(prefilters){
    // const removables = ref(prefilters.value.filter(p=>p.removable));
    const active = ref(prefilters.value.filter(p=>p.removable && p.active !== false));

    const activePrefilters = computed(function(){
        return [...prefilters.value.filter(p=>!p.removable), ...active.value];
    });

    const prefiltersOptions = computed(function(){
        const res = [];
        for(const pf of prefilters.value){
            if(pf.removable){
                res.push({
                    label: pf.label || pf.name,
                    value: pf,
                });
            }
        }
        return res;
    });

    const prefiltersModel = computed({
        get(){
            return active.value.map(function(o){
                return {
                    label: o.label || o.name,
                    value: o,
                }
            });
        },
        set(val){
            active.value = val.map(v=>v.value);
        }
    });

    return {
        activePrefilters, prefiltersModel, prefiltersOptions
    }
}

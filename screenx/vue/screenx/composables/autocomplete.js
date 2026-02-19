import axios from "axios";
import {ref} from "vue";
import {urls} from "@screenx/core/utils.js";

export function modelAutocomplete(
// <<<<<<< HEAD
//     model, opts=null, prefilter=null, prefilterExclude=null, orderBy=null,
//     keepObject=false, extraParams=null, optionsSort=null, naturalKey=false,
//     url=null
// =======
    model, opts=null, prefilter=null, prefilterExclude=null, keepObject=false,
    extraParams=null, optionsSort=null, naturalKey=false, url=null
// >>>>>>> master
){
    const optionsLocal = ref(opts);
    const options = ref([]);
    const overflow = ref(false);
    const totalCount = ref(0);
    const init = ref(false);

    async function refreshLocalOptions(force=true){
        if(force || optionsLocal.value === null){
            if(!model.value){
                init.value = true;
                return;
            }
            const resOpts = [];
            const req = await axios.get(url || (await urls("model-autocomplete")), {
                params: {
                    model: model.value,
                    q: "__GET__",
                    prefilter: prefilter && prefilter.value ? JSON.stringify(prefilter.value) : null,
                    prefilter_exclude: prefilterExclude && prefilterExclude.value ? JSON.stringify(prefilterExclude.value) : null,
                    ...(extraParams ? extraParams.value : {})
                }
            });
            
            const res = req.data.results;

            if(res){
                for(const obj of res){
                    const opt = {
                        label: obj._label,
                        value: obj[naturalKey ? '_natural_key' : "pk"],
                    };
                    if(keepObject){
                        opt.object = obj;
                    }
                    resOpts.push(opt);
                }
                if(optionsSort && optionsSort.value){
                    resOpts.sort(optionsSort.value);
                }
                optionsLocal.value = resOpts;
                options.value = [...optionsLocal.value];
            }
            else{
                optionsLocal.value = false;
            }
            init.value = true;
        }

    }

    // refreshLocalOptions(false);

    function filterLocal(query){
        if(query){
            const vs = query.toLowerCase().split(/\s+/);
            const res = [];
            for(const ol of optionsLocal.value){
                const chv = ol.label.toLowerCase();
                let add = true;
                if(String(ol.value) != query){
                    for(const v of vs){
                        if(chv.indexOf(v) < 0){
                            add = false;
                            break;
                        }
                    }
                }
                if(add){
                    res.push(ol);
                }
            }
            options.value = res;
        }
        else{
            options.value = [...optionsLocal.value];
        }
    }

    async function filterServer(val){
        const params = {
            model: model.value,
            prefilter: prefilter && prefilter.value ? JSON.stringify(prefilter.value) : null,
            prefilter_exclude: prefilterExclude && prefilterExclude.value ? JSON.stringify(prefilterExclude.value) : null,
            ...(extraParams ? extraParams.value : {})
        }
        if(Array.isArray(val)){
            params.pk = val;
        }
        else{
            params.q = val;
        }
        return (await axios.get(url || (await urls("model-autocomplete")), {params})).data;

    }

    async function _filterServer(val){
        const res = await filterServer(val);
        const opts = [];
        for(const fk of res.results){
            const opt = {
                label: fk._label,
                value: fk[naturalKey ? "_natural_key" : "pk"],
            }
            if(keepObject){
                opt.object = fk;
            }
            opts.push(opt);
        }
        if(optionsSort && optionsSort.value){
            opts.sort(optionsSort.value);
        }
        options.value = opts;
        totalCount.value = res.count;
        overflow.value = res.count > res.results.length;

    }

    async function filter(query){
        if(optionsLocal.value){
            filterLocal(query);
        }
        else{
            await _filterServer(query);
        }
    }

    // function focus(){
    //     if(!init.value){
    //         console.log("focus");
    //     }
    // }

    return {
        options, filter, overflow, totalCount, optionsLocal, refreshLocalOptions, filterServer, init
    }

}

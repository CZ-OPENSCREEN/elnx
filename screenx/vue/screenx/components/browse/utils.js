import {defineAsyncComponent, ref} from "vue";
import {keySort, hasKey} from "@screenx/core/utils";

export function simpleFilter(objects, filterMap, filterValues){
    return objects.filter((obj)=>{
        for(const fname of Object.keys(filterValues)){
            const filter = filterMap[fname];
            if(filter.filter){
                return filter.filter(obj);
            }
            let fval = filterValues[fname];
            const val = filter.value(obj);
            if(val === null){
                return false;
            }

            if(filter.type == "num"){
                const tval = fval.value;
                switch(fval.mode){
                    case "range":
                        if(val < tval || val > fval.value2){
                            return false;
                        }
                        break;
                    case "lt":
                        if(val >= tval){
                            return false;
                        }
                        break;
                    case "lte":
                        if(val > tval){
                            return false;
                        }
                        break;
                    case "gt":
                        if(val <= tval){
                            return false;
                        }
                        break;
                    case "gte":
                        if(val < tval){
                            return false;
                        }
                        break;
                    case "exact":
                        if(val != tval){
                            return false;
                        }
                        break;
                }   
            }
            else if(filter.type == "str"){
                const tval = fval.value.toLowerCase();
                const sval = val.toLowerCase();
                switch(fval.mode){
                    case "startswith":
                        if(!tval.startsWith(sval)){
                            return false;
                        }
                        break;
                    case "endswith":
                        if(!tval.endsWith(sval)){
                            return false;
                        }
                        break;
                    case "contains":
                        if(!tval.includes(sval)){
                            return false;
                        }
                        break;
                }
            }
            else if(filter.type == "id"){
                let setVals = fval.values;
                if(setVals.constructor === Array){
                    setVals = new Set(setVals);
                    filterValues[fname].values = setVals;
                }
                return setVals.has(val);
            }
            else if(filter.type == "bool"){
                return fval.value === val;
            }
        }
        return true;
    });
}


export function idFilterSortMap(filter){
    /* Create sortmap for evaluated ID filter */
    if(filter.data && filter.data.ids){
        const sortMap = {};
        const ids = filter.data.ids;
        for(let i=0; i<ids.length; i++){
            sortMap[ids[i]] = i;
        }
        return sortMap;
    }
    return null;

}


export function getHooks(cfg, type){
    // const components = [], props = [];
    // if(!names){
    //     names = [];
    // }
    // if(!names.includes("default")){
    //     names.push("default");
    // }
    const res = {};
    for(const h of cfg.hooks[type] || []){
        const name = h.name || "default";
        if(!hasKey(res, name)){
            res[name] = [];
        }
        if(h.component){
            res[name].push({
                ...h,
                _component: defineAsyncComponent(
                    ()=>import(`@screenx/${h.module}/browse/hooks/${h.component}`)
                )
            })
            if(h.name == name || (name == "default" && !h.name)){
                // props.push({...h});
                // components.push();
            }
        }

    }
    for(const rn of Object.keys(res)){
        const attributes = res[rn];
        const components = []
        attributes.sort(keySort(o=>o.sort ?? 100));
        for(const k of attributes){
            components.push(k._component);
            delete k._component;
        }
        res[rn] = {
            components, attributes: ref(attributes),
        }


    }

    return res;
}


export function getHookMap(cfg, type){
    const res = {};
    const hooks = getHooks(cfg, type)
    for(const ht of Object.keys(hooks)){
        const {components, attributes} = hooks[ht];
        for(let i=0; i<components.length; i++){
            res[attributes.value[i].component] = components[i];
        }
    }
    return res;
}


export function hookProps(){
    const enrich = ref({});

    function onEnrich(name, value){
        const v = {...enrich.value}
        v[name] = value;
        enrich.value = v;
    }
    return {enrich, onEnrich}

}


export function getHooksProps(cfg, type){
    const props = hookProps();
    const res = {};
    const hooks = getHooks(cfg, type);
    for(const hn of Object.keys(hooks)){
        res[hn] = {...props, ...hooks[hn]};
    }
    return res;
}


export function getHookScripts(cfg, type){
    const res = {};
    for(const h of cfg.hooks[type] || []){
        if(h.script){
            const name = h.name || "default";
            if(!hasKey(res, name)){
                res[name] = [];
            }
            res[name].push(import(`@screenx/${h.module}/browse/hooks/${h.script}`));
        }
        // const name = h.name || "default";
        // if(!hasKey(res, name)){
        //     res[name] = [];
        // }
        // if(h.component){
        //     res[name].push({
        //         ...h,
        //         _component: defineAsyncComponent(
        //             ()=>import(`@screenx/${h.module}/browse/hooks/${h.component}`)
        //         )
        //     })
        //     if(h.name == name || (name == "default" && !h.name)){
        //         // props.push({...h});
        //         // components.push();
        //     }
        // }

    }

    return res;

}
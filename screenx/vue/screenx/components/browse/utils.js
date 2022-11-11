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
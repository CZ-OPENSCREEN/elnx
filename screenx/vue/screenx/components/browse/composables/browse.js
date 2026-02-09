import {ref, computed, watch} from "vue";
import BitSet from "bitset";


const boolFcs = new Set(["and", "or", "andNot"]);


function _getQueryIds(ids, baseFp, filters=null, sortMap=null, sortOrder=false){
    const q = [];
    let queryFp = baseFp.clone();
    if(filters === null){
        filters = [];
    }

   for(const filter of filters){
        if(filter.bfp){
            let boolFc = filter.bool;
            if(!boolFcs){
                boolFc = "and";
            }
            else if(!boolFcs.has(boolFc)){
                console.warn(`Unsupported boolean opeartor '${boolFc}'. Supported operators are: ${[...boolFcs].join(", ")}`);
                boolFc = "and";
            }
            queryFp = queryFp[boolFc](filter.bfp);
        }
    }

    let idx = 0;
    for(const b of queryFp){
        if(b){
            q.push(ids[idx]);
        }
        idx++;
    }
    if(sortMap){
        q.sort((a, b)=>{
            const v1 = sortMap[a], v2 = sortMap[b];
            if(v1 === undefined && v2 !== undefined){
                return 1 * (sortOrder ? -1 : 1);
            }
            else if(v1 !== undefined && v2 === undefined){
                return -1 * (sortOrder ? -1 : 1);
            }
            else{
                return v1 - v2;
            }
        });
    }
    else{
        q.sort((a, b)=>{
            return a - b;
        });
    }
    if(sortOrder){
        q.reverse();
    }
    return q;
}


export function browse(){
    const page = ref(1);
    const onPage = ref(20);
    const filters = ref([]);
    const ids = ref(null);
    const queryIds = ref(null);
    const sortMap = ref({});
    const sortOrder = ref(false);

    const baseFp = new BitSet();

    function getQueryIds(){
        queryIds.value = _getQueryIds(ids.value, baseFp, filters.value, sortMap.value, sortOrder.value);
    }

    const records = computed(()=>{
        if(queryIds.value === null){
            return 0;
        }
        return queryIds.value.length;
    });

    const recFirst = computed(()=>{
        return (page.value - 1) * onPage.value;
    });

    const recLast = computed(()=>{
        return Math.min(recFirst.value + onPage.value, records.value);
    });

    const idsPage = computed(()=>{
        const ids = [];
        for(let i = recFirst.value; i<recLast.value; i++){
            ids.push(queryIds.value[i]);
        }
        return ids;
    });
    
    const pages = computed(()=>{
        return Math.ceil(records.value / onPage.value);
    });


    function setIds(val){
        ids.value = val;
        baseFp.clear();
        baseFp.setRange(0, ids.value.length - 1, 1);
    }

    watch(queryIds, function(){
        if(page.value > pages.value){
            page.value = 1;
        }
    }, {deep: true});

    return {
        page,
        onPage,
        recFirst,
        recLast,
        pages,
        idsPage,
        setIds,
        ids,
        filters,
        getQueryIds,
        queryIds,
        sortMap,
        sortOrder,
        records,
    }
}


export function fp2idlist(fp, from=1){
    const bfp = new BitSet(fp);
    const ids = [];
    let id = from;
    for(const i of bfp){
        if(i){
            ids.push(id);
        }
        id++
    }
    return ids;
}


export function decodeHash(showDetail=null){
    const bool2name = {"&": "and", "|": "or", "-": "andNot"}
    const res = {
        sortBy: {
            index: null,
            order: null,
        },
        // page: 1,
        // onPage: 20,
        filters: [],
    };

    const xargs_re = /([a-zA-Z0-9]+)=(?:(-?\d+(?:\.\d+)?)|(?:'([^']+?)')|(null)|((?:true)|(?:false))|(?:\[([^\]]+)\]))/g;
    const xfc_re = /(&|\||-)?([a-zA-Z_@]+){(.*?)}+/g;

    // let empty = true;
    let i = 0;
    // xregexp.forEach(window.location.hash, xfc_re, function(match){
    for(const match of window.location.hash.matchAll(xfc_re)){

        // const boolval = match[1], fcname = match[2], fcargs = match[3];
        const [, boolval, fcname, fcargs] = match;

        // if(fcname == "page"){
        //     const page = parseInt(fcargs);
        //     if(page){
        //         res.page = page;
        //     }
        //     return;
        // }

        if(fcname == '@'){
            try{
                let [page, onPage, detailId] = fcargs.split(",");
                if(page && onPage){
                    res.page = page;
                    res.onPage = onPage;
                }
                if(detailId && showDetail){
                    showDetail(detailId);
                }

            }
            catch(e){
                console.warn("Invalid page parameter");
            }
            continue;
        }

        // empty = false;
        let bool = boolval;
        if(bool === undefined){
            bool = "&";
        }

        const r = {
            name: fcname,
            bool: bool2name[bool],
            value: {}
        };
        if(r.name == "filter"){
            r.filterProps = {
                noMode: true,
            };
        }

        // xregexp.forEach(fcargs, xargs_re, function(m2){
        for(const m2 of fcargs.matchAll(xargs_re)){
            let val;
            const [, argname, numval, strval, nullval, boolval, arrayval] = m2;
            if(argname == 'sort'){
                res.sortBy.index = i;
                res.sortBy.order = strval == 'DESC';
                continue;
            }
            if(numval){
                val = Number(numval);
            }
            else if(nullval){
                val = null;
            }
            else if(boolval){
                val = boolval == 'true';
            }
            else if(arrayval){
                val = arrayval.split(",").map(x=>decodeURIComponent(x));
            }
            else{
                val = decodeURIComponent(strval);
            }
            r.value[argname] = val;
        }
        res.filters.push(r);
        i++;
    }

    return res;

}

export function getFilterHash(filters, sortFilter=null, sortOrder=false, page=1, onPage=20, detailId=null){
    const res = [];
    const bool2symbol = {
        "and": "",
        "or": "|",
        "andNot": "-",
    }
    for(const f of filters){
        if(f.type == "id" && f.value && f.value.values && f.value.values.length > 50){
            continue;
        }
        const args = [];
        const val = f.value;
        if(val){
            // continue;
            for(const arg of Object.keys(val)){
                let v = val[arg];
                if(v === undefined){
                    continue;
                }
                if(v === null){
                    v = "null";
                }
                else if(v.constructor === Array){
                    v = `[${v.map(x=>encodeURIComponent(x)).join(',')}]`;
                }
                else if(v.constructor == String){
                    v = `'${encodeURIComponent(v)}'`
                }
                args.push(`${arg}=${v}`);
            }
        }
        if(sortFilter !== null && sortFilter === f){
            args.push(`sort='${sortOrder ? 'DESC' : 'ASC'}'`);
        }

        if(args.length){
            res.push(`${bool2symbol[f.bool || "and"]}${f.name}{${args.join(",")}}`);
        }
    }
    if(page > 1 || detailId){
        const vals = [page, onPage];
        if(detailId){
            vals.push(detailId);
        }
        res.push(`@{${vals.join(",")}}`);
    }
    return res.join("");
    // const ret = res.join("")
}


export function encodeHash(filters, sortFilter=null, sortOrder=false, page=1, onPage=20, detailId=null){
    window.location.hash = getFilterHash(filters, sortFilter, sortOrder, page, onPage, detailId);

}
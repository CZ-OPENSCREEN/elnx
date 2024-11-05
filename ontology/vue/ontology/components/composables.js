import axios from "axios";
import {ref, computed, reactive} from "vue";
import {scroll, Cookies, Notify} from 'quasar'
const {getScrollTarget, setVerticalScrollPosition} = scroll;

import {highlight, urls} from "@screenx/core/utils";


function processNodes(nodes){
    for(const node of nodes){
        if(node.children === true){
            delete node.children;
            node.lazy = true;
        }
        else if(node.children && node.children.constructor === Array){
            processNodes(node.children);
        }
    }
    return nodes;
}


export const ontologyLabels = reactive(new Map());

async function getOntologies(onts){
    const fonts = onts.filter(o=>!ontologyLabels.has(o) || ontologyLabels.get(o) === null);

    if(fonts.length){
        const resp = await axios(await urls("ontology:ols-ontology"), {
            params: {
                ontology: fonts.join(","),
            }
        });
        const res = resp.data.ontologies;
        for(const o of Object.keys(res)){
            ontologyLabels.set(o, res[o]);
        }
    }
}

export function serviceOntologyHref(val, subset=null){
    getOntologies([val.value || val.label || val]);
    let name, service;
    if(val.constructor === String){
        const ont = ontologyLabels.get(val);
        if(!ont){
            return;
        }
        name = val;
        service = ont.service;
    }
    else{
        name = val.value;
        service = val.service;
    }
    switch(service){
        case "ols":
            let url = `https://www.ebi.ac.uk/ols4/ontologies/${name}`;
            
            if(subset !== null){
                url = `${url}/classes/${encodeURIComponent(subset[0])}`
            }
            return url;
        case "cellosaurus":
            return "https://www.cellosaurus.org";
        case "kegg":
            return "https://www.kegg.jp";
    }

}

export function serviceTermHref(opt){
    getOntologies([opt.ontology]);
    const service = ontologyLabels.get(opt.ontology)?.service;
    switch(service){
        case "ols":
            const iri = encodeURIComponent(encodeURIComponent(opt.value));
            return `https://www.ebi.ac.uk/ols4/ontologies/${opt.ontology || activeOntology.value}/classes/${iri}`;
    }
    return opt.value;
}


export function ontologySearch(ontology, activeOntology, subset, tree, defaultValues, name, suggestion, service){

    const options = ref([]);
    const overflow = ref(0);
    let rt = null;
    // const labels = ref({});

    (async function(){
        let val = ontology.value;
        if(val.constructor !== Array){
            val = [val];
        }
        // val = val.join(",");
        const fval = [];
        for(const v of val){
            if(!ontologyLabels.has(v)){
                ontologyLabels.set(v, null);
                fval.push(v);
            }
        }
        if(fval.length){
            await getOntologies(fval);
            // const resp = await axios(await urls("ontology:ols-ontology"), {
            //     params: {
            //         ontology: fval.join(","),
            //     }
            // });
            // const res = resp.data.ontologies;
            // for(const o of Object.keys(res)){
            //     ontologyLabels.set(o, res[o]);
            // }
        }
    }())


    const ontologyVals = computed(function(){
        const ontVal = ontology.value;
        return ontVal.constructor === String ? ontVal : ontVal.join(",")
    });

    async function searchLocal(val){
        // const res = await axios(`/ontology/${ontology.value}/search`, {
        const res = await axios(await urls("ontology:search", [ontologyVals.value]), {
            params: {
                term: val,
                subset: subset.value || null,
                limit: 100,
            }
        });
        const opts = [];
        for(const {name, label, iri: value} of res.data.results){
            const highlightLabel = highlight(name, val.split(/\s+/));
            opts.push({
                highlightLabel, value, label
            });
        }
        overflow.value = res.data.overflow || 0;
        return opts;
        // options.value = opts;
        // update();
    }

    async function searchOls(val, index=0){
        const ontVal = ontology.value;
        const resp = await axios.get(await urls("ontology:ols-search"), {
            params: {
                ontology: ontologyVals.value,
                q: val,
                childrenOf: subset.value,
                service: service.value,
                index,
            }
        });
        const res = [];
        for(const r of resp.data.results){
            res.push({
                value: r.iri,
                highlightLabel: r.highlightLabel || r.label,
                label: r.label,
                ontology: r.ontology_name,
                obo_id: r.obo_id,
            });
        }

        return res;
    }

    const lmopt = ref({
        _loadMore: true,
        active: false,
        disable: true,
        label: "Load more...",
        value: null,
    });

    const lastQuery = ref(null);
    const queryIdx = ref(0);

    async function filterFn(val, update, abort){
        // if(val == "" && defaultValues && defaultValues.value){
        //     const res = await axios(`/ontology/${ontology.value}/search`, {
        //         params: {
        //             node_ids: defaultValues.value,
        //             subset: subset.value || null,
        //         }
        //     });
        //     const opts = [];
        //     for(const {iri: value, label} of res.data.results){
        //         opts.push({
        //             value, label, highlightLabel: label
        //         });
        //     }
        //     options.value = opts;
        //     update();
        //     return;
        // }
        queryIdx.value = 0;
        if(val == ""){
            if(suggestion && suggestion.value){
                const res = await suggestion.value(name.value);
                options.value = res;
                update();
                return;
            }
            else{
                abort();
            }
            lastQuery.value = null;
        }
        if(val.length < 2){
            abort();
            lastQuery.value = null;
            return;
        }
        lastQuery.value = val;

        const t = Date.now();
        rt = t;


        // // const res = await axios(`/ontology/${ontology.value}/search`, {
        // const res = await axios(await urls("ontology:search", [ontology.value]), {
        //     params: {
        //         term: val,
        //         subset: subset.value || null,
        //         limit: 100,
        //     }
        // });
        const opts = await(service.value ? searchOls(val) : searchLocal(val));
        if(rt != t){
            return;
        }
        // const opts = [];
        // for(const {name, label, iri: value} of res.data.results){
        //     const highlightLabel = highlight(name, val.split(/\s+/));
        //     opts.push({
        //         highlightLabel, value, label
        //     });
        // }
        // overflow.value = res.data.overflow || 0;
        update(function(){
            if(opts.length >= 20){
                opts.push(lmopt.value);
            }
            options.value = opts;
        });
        // update();
    }

    async function loadMore(){
        lmopt.value.active = true;
        const nuOpts = service.value ? await searchOls(lastQuery.value, ++queryIdx.value) : [];
        const li = options.value.length - 1;
        if(options.value[li] === lmopt.value){
            options.value.splice(li, 1);
        }
        if(nuOpts.length){
            options.value.push(...nuOpts, lmopt.value);

        }
        lmopt.value.active = false;
    }

    async function getNode(node_id=null, ontology=null){
        const res = await axios.get(
            // `/ontology/${ontology.value}/node`,
            await urls("ontology:node", [ontology || activeOntology.value]),
            {
                params: {
                    node_id,
                    subset: subset.value || null,
                }
            }
        );
        return processNodes(res.data.children);
    }

    async function getTree(node_id=null, ontology){
        // const res = await axios.get(`/ontology/${ontology.value}/tree`, {
        const res = await axios.get(
            await urls("ontology:tree", [ontology || activeOntology.value]),
            {
                params: {
                    node_id: node_id,
                    subset: subset.value || null,
                }
            }
        );
        return processNodes(res.data.tree);
    }

    async function scrollToSelectedNode(){
        await this.$nextTick();
        if(!tree || !tree.value){
            return;
        }
        this.treeComponent.expandAll();
        await this.$nextTick();
        const elm = document.getElementsByClassName("q-tree__node--selected")[0];
        setTimeout(()=>{
            const target = getScrollTarget(elm);
            setVerticalScrollPosition(
                target,
                elm.getBoundingClientRect().y - window.innerHeight / 2,
                100
            );
        }, 1500);
    }

    return {
        filterFn, options, getNode, scrollToSelectedNode, getTree, overflow, loadMore
    }
}

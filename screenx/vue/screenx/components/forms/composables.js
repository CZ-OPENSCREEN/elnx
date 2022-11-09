import axios from "axios";
import {ref, nextTick, computed} from "vue";
import {scroll, Cookies, Notify} from 'quasar'
const {getScrollTarget, setVerticalScrollPosition} = scroll;

import {highlight, urls} from "/src/screenx/utils";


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


export function onotlogySearch(ontology, subset, tree, defaultValues, name){

    const options = ref([]);
    const overflow = ref(0);
    let rt = null;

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
        if(val == ""){
            const res = (await axios(
                await urls("experiments:ontology-suggestion"),
                {
                    params: {
                        name: name.value,
                    }
                }
            )).data;
            if(res.results.length){
                const opts = [];
                for(const {iri, label, cnt} of res.results){
                    let highlightLabel = `${label}${iri === null ? ` <b>(custom value)</b>` : ''}`;
                    const opt = {
                        value: iri,
                        label,
                        highlightLabel,
                        count: cnt
                    }
                    if(iri === null){
                        opt.custom = true;
                    }
                    opts.push(opt);
                }
                options.value = opts;
                update();
                return;
            }
        }
        if(val.length < 2){
            abort();
            return;
        }

        const t = Date.now();
        rt = t;


        const res = await axios(`/ontology/${ontology.value}/search`, {
            params: {
                term: val,
                subset: subset.value || null,
                limit: 100,
            }
        });
        if(rt != t){
            return;
        }
        const opts = [];
        for(const {name, label, iri: value} of res.data.results){
            const highlightLabel = highlight(name, val.split(/\s+/));
            opts.push({
                highlightLabel, value, label
            });
        }
        overflow.value = res.data.overflow || 0;
        options.value = opts;
        update();
    }

    async function getNode(node_id=null){
        const res = await axios.get(
            `/ontology/${ontology.value}/node`,
            {
                params: {
                    node_id,
                    subset: subset.value || null,
                }
            }
        );
        return processNodes(res.data.children);
    }

    async function getTree(node_id=null){
        const res = await axios.get(`/ontology/${ontology.value}/tree`, {
            params: {
                node_id: node_id,
                subset: subset.value || null,
            }
        });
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
        filterFn, options, getNode, scrollToSelectedNode, getTree, overflow
    }
}


export function editFormSubmit(objectId, formEl, urlCreate, urlEdit, emit, errors, noSuccess){

    const postUrl = computed(()=>{
        if(objectId.value){
            return urlEdit.value.replace("0000", objectId.value);
        }
        else{
            return urlCreate.value;
        }
    });
    
    const loading = ref(false);

    async function submit(evt){
        evt.preventDefault();
        const fd = new FormData(formEl.value);
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        if(noSuccess && noSuccess.value){
            fd.set("no_success_message", "1");
        }
        loading.value = true;
        const res = (await axios.post(postUrl.value, fd)).data;
        loading.value = false;
        if(res.url){
            // window.location = res.url;
            if(emit){
                emit("success", res.url)
            }
        }
        if(res.errors){
            Notify.create({
                message: [...res.errors, ...(res.form?.errors.__all__ || [])].join("<br>"),
                html: true,
                type: "negative",
            });
        }
        if(res.form){
            errors.value = res.form.errors;
        }
        return res;
    }

    return {
        submit, loading
    }
}


// export function ontologyTree(){
//     // async function getNode(node_id=null){
//     //     const res = await axios.get(
//     //         `/ontology/${this.ontology}/node`,
//     //         {
//     //             params: {
//     //                 node_id,
//     //                 subset: this.subset || null,
//     //             }
//     //         }
//     //     );
//     //     return processNodes(res.data.children);
//     // }

//     async function getTree(node_id=null){
//         this.treeLoading = true;
//         if(node_id === null){
//             this.tree = await this.getNode();
//         }
//         else{
//             const res = await axios.get(`/ontology/${this.ontology}/tree`, {
//                 params: {
//                     node_id: node_id,
//                     subset: this.subset || null,
//                 }
//             });
//             this.selectedKey = node_id;
//             this.tree = processNodes(res.data.tree);
//             this.treeSearch = null;
//             await this.$nextTick();
//             this.treeComponent.expandAll();
//             await this.$nextTick();
//             const elm = document.getElementsByClassName("q-tree__node--selected")[0];
//             setTimeout(()=>{
//                 const target = getScrollTarget(elm);
//                 setVerticalScrollPosition(
//                     target,
//                     elm.getBoundingClientRect().y - window.innerHeight / 2,
//                     100
//                 );
//             }, 1500);
//         }
//         this.treeLoading = false;
//     },
// }
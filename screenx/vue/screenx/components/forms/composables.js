import axios from "axios";
import {ref,computed} from "vue";
import {scroll, Cookies, Notify} from 'quasar'
const {getScrollTarget, setVerticalScrollPosition} = scroll;

import {highlight} from "@screenx/core/utils.js";
import {escapeHtml} from "@vue/shared"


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


export function ontologySearch(ontology, subset, tree, defaultValues, name, suggestion){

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
            if(suggestion && suggestion.value){
                const res = await suggestion.value(name.value);
                options.value = res;
                update();
                return;
            }
            else{
                abort();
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


export function editFormSubmit(objectId, formEl, urlCreate, urlEdit, emit, errors, noSuccess=null, modFd=null, metadataRefs){

    const postUrl = computed(()=>{
        if(objectId.value){
            return urlEdit.value.replace("0000", objectId.value);
        }
        else{
            return urlCreate.value;
        }
    });
    
    const loading = ref(false);

    async function submit(evt, url=null){
        evt.preventDefault();
        const fd = new FormData(formEl.value);
        /*const metadata = {};
        for (const meta of Object.keys(metadataRefs.value)) {
            try {
                if (metadataRefs.value[meta].validate()) {
                    metadata[meta] = metadataRefs.value[meta].save();
                } else {
                    throw new Error;
                }
                } catch (err) {
                Notify.create({
                    message: "Please fix errors in metadata",
                    type: "negative",
                });
                return;
            }
        }*/
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        // fd.set("metadata", JSON.stringify(metadata));
        if(noSuccess && noSuccess.value){
            fd.set("no_success_message", "1");
        }
        if(modFd){
            modFd(fd);
        }
        loading.value = true;
        let res;
        try{
            res = (await axios.post(url || postUrl.value, fd)).data;
        }
        catch(e){
            Notify.create({
                message: "Unexpected error",
                type: "negative",
            })
            loading.value = false;    
            return;
        }
        loading.value = false;
        if(res.url){
            // window.location = res.url;
            if(emit){
                emit("success", res.url)
            }
        }
        if(res.errors){
            Notify.create({
                message: [...res.errors, ...(res.form?.errors.__all__ || [])].map(escapeHtml).join("<br>"),
                html: true,
                type: "negative",
            });
        }
        else{
            errors.value = {};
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

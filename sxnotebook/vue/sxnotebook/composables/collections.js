import {ref, computed, reactive} from "vue";
import {Dialog, Cookies, Notify} from "quasar";
import axios from "axios";
import {urls, DefaultDict, hasKey} from "@screenx/core/utils";


export default function(project, collectionId, emit){
    const collectionMap = reactive({});
    let coll2children;
    const nodesExpanded = ref([]);
    const nodes = ref(null);
    const projectSummary = ref(null);
    const rootCollection = ref(null);

    const colId = ref(collectionId.value);
    const collection = computed({
        get(){
            if(nodes.value == null){
                return false;
            }
            return collectionMap[colId.value] || null;
        },
        set(val){
            colId.value = val;
        }
    });

    async function getCollections(id, all=null){
        let params;
        if(all !== null){
            params = {
                params: {
                    all: all ? 1 : 0,
                }
            }
        }
        return (await axios.get(
            await urls(
                "notebook:collection-tree",
                [project.value.id, id]
            ), params
        )).data;

    }

    const collectionCount = computed(function(){
        return Object.keys(collectionMap).length;
    });

    async function initCollections(activeColl=null){
        const tree = [];
        if(activeColl === null){
            activeColl = collection.value?.id || 0;
        }
        const res = await getCollections(activeColl);
        const collections = res.collections;
        // collectionCount.value = collections.length;
        // projectSummary.value = res.project;
        // emit("update:projectSummary", projectSummary.value);

        // const nes = new Set(...nodesExpanded.value);
        coll2children = new DefaultDict(Array);

        for(const c of collections){
            collectionMap[c.id] = c;
        }

        for(const c of collections){
            if(c.is_root_node){
                // tree.push(c);
                rootCollection.value = c;
                emit("update:rootCollection", rootCollection.value);
                continue
            }
            if(c.parent_id){
                const parent = collectionMap[c.parent_id];
                if(parent.is_root_node){
                    tree.push(c)
                }
                else{
                    coll2children[c.parent_id].push(c.id);
                }
                // child2parent[c.id] = c.parent_id || null;
            }
        }

        for(const r of tree){
            addChildren(r);
        }

        nodes.value = tree;

        if(collection.value){
            let parent = collectionMap[collection.value.id];
            while(parent){
                // nes.add(parent);
                // nodesExpanded.value.push(parent);
                parent = collectionMap[parent.parent_id];
            }
        }
        // nodesExpanded.value = [...nes];
    }

    initCollections(collectionId.value || 0);

    function addChildren(n){
        if(hasKey(coll2children, n.id)){
            n.children = [];
            for(const child_id of coll2children[n.id]){
                const child = collectionMap[child_id];
                addChildren(child);
                n.children.push(child);
            }
            delete n.lazy;
        }
        else if(!n.is_leaf_node){
            n.lazy = true;
        }
        return n;
    }

    async function getChildren({done, key}){
        const res = (await axios.get(await urls("notebook:get-child-collections", [key]))).data;
        for(const c of res.collections){
            addChildren(c);
            collectionMap[c.id] = c;
        }
        return done(res.collections);
    }

    function replaceCollection(array, col, root=true){
        for(let i=0; i<(root ? array.value : array).length; i++){
            const c = (root ? array.value : array)[i];
            if(c.id == col.id){
                (root ? array.value : array)[i] = col;
            }
        }
    }

    async function fetchCollectionTree(colId){
        /*
            fetch collection sub-tree up to the node with ID: colId
            and merge it with current tree
        */
        const colls = (await getCollections(colId, false)).collections;
        const cm = {};
        for(const c of colls){
            cm[c.id] = c;
        }
        let appendTo;
        let current = cm[colId];
        while(!appendTo){
            if(!current.parent_id){
                break
            }
            if(hasKey(collectionMap, current.parent_id)){
                appendTo = collectionMap[current.parent_id];
            }
            else{
                current = cm[current.parent_id];
            }
        }
        if(!appendTo){
            return;
        }
        for(const c of colls){
            if(!hasKey(collectionMap, c.id)){
                collectionMap[c.id] = c;
                coll2children[c.parent_id].push(c.id);
            }
        }
        addChildren(appendTo);

    }

    function updateCollectionTree(coll){
        collectionMap[coll.id] = addChildren(coll);
        if(coll.is_root_node){
            rootCollection.value = coll;
            emit("update:rootCollection", coll);
        }
        else{
            if(coll.parent_id == rootCollection.value.id){
                replaceCollection(nodes, coll);
            }
            else{
                const parent = collectionMap[coll.parent_id];
                replaceCollection(parent.children, coll, false);
            }
        }
    }

    function addCollectionTree(coll){
        collectionMap[coll.id] = coll;
        parent = collectionMap[coll.parent_id];
        if(parent.is_root_node){
            nodes.value.push(coll);
        }
        else{
            if(!parent.children){
                parent.children = [];
            }
            parent.children.push(coll);
            if(nodesExpanded.value.indexOf(parent.id) < 0){
                nodesExpanded.value.push(parent.id);
            }
        }
        // if(coll.parent_id){
        // }
        // else{
        // }
    }

    const selectedNode = ref(colId.value || null);

    function getCollectionParents(coll=null){
        let cc = coll === null ? collection.value : coll;
        const res = [];
        if(cc){
            while(cc.parent_id){
                // cc = id2node[cc.parent_id];
                cc = collectionMap[cc.parent_id];
                if(!cc.is_root_node){
                    res.unshift(cc);
                }
            }
        }
        return res;
    }

    const addNewCol = ref(false);
    const newColName = ref("");
    const newColTags = ref([]);

    async function newColConfirm(){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("name", newColName.value);
        fd.set("project", project.value.id);
        fd.set("tags", newColTags.value.map(t=>t.name));
        if(collection.value){
            fd.set("collection", collection.value.id);
        }
        const res = (await axios.post(
            await urls("notebook:collection"),
            fd
        )).data;

        if(res.status){
            addCollectionTree(res.object);
            // collection.value = res.object.id;
            emit("update:collection", res.object.id)
            addNewCol.value = false;
        }
        else if(res.message){
            Notify.create({
                message: res.message,
                type: "negative",
            });
        }
    }

    function addCollection(){
        newColName.value = "";
        newColTags.value = [];
        addNewCol.value = true;
        return;
        // Dialog.create({
        //     title: `Add new collection to ${collection.value ? collection.value.name : project.value.name}`,
        //     prompt: {
        //         model: "",
        //         type: "text",
        //         label: "Collection name",
        //         isValid: val=>val.length > 2,
        //     },
        //     cancel: true,
        // }).onOk(async function(name){
        //     const fd = new FormData();
        //     fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        //     fd.set("name", name);
        //     fd.set("project", project.value.id);
        //     if(collection.value){
        //         fd.set("collection", collection.value.id);
        //     }
        //     const res = (await axios.post(
        //         await urls("notebook:collection"),
        //         fd
        //     )).data;
        //     if(res.status){
        //         addCollectionTree(res.object);
        //         collection.value = res.object.id;

        //         // setCollection(res.object.id);
        //         // window.location = res.object.url;
        //     }
        //     else if(res.message){
        //         Notify.create({
        //             message: res.message,
        //             type: "negative",
        //         });
        //     }
        // });
    }

    async function moveColection(coll, target){
        const res = await axios.patch(
            await urls("notebook:collection"), 
            {
                project: project.value.id,
                collection: coll.id,
                target: target?.id,
            },
            {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            }
        );
        const rd = res.data;
        if(rd.status){
            await initCollections();
            if(target && !nodesExpanded.value.includes(target.id)){
                nodesExpanded.value.push(target.id);
            }
            Notify.create({
                message: `Collection <b>${coll.name}</b> moved`,
                html: true,
                type: "positive",
            })
        }
        else{
            Notify.create({
                message: rd.message,
                type: "negative",
            })
        }
    }

    async function sortColections(coll, order){
        const res = await axios.patch(
            await urls("notebook:collection"), 
            {
                project: project.value.id,
                collection: coll.id,
                order,
                action: "sort",
            },
            {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            }
        );
        const rd = res.data;
        if(rd.status){
            await initCollections();
            // if(target && !nodesExpanded.value.includes(target.id)){
            //     nodesExpanded.value.push(target.id);
            // }
            Notify.create({
                message: coll.is_root_node ? "Root collections were sorted" : `Sub-collection of <b>${coll.name}</b> were sorted`,
                html: true,
                type: "positive",
            })
        }
        else{
            Notify.create({
                message: rd.message,
                type: "negative",
            })
        }
    }

    async function renameColection(coll, name){
        const res = await axios.put(
            await urls("notebook:collection"), 
            {
                project: project.value.id,
                collection: coll.id,
                name,
            },
            {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            }
        );
        const rd = res.data;
        if(rd.status){
            updateCollectionTree(rd.object);
            Notify.create({
                message: `Collection <b>${coll.name}</b> renamed to <b>${rd.object.name}</b>`,
                html: true,
                type: "positive",
            })
        }
        else{
            Notify.create({
                message: rd.message,
                type: "negative",
            })
        }
    }

    async function deleteCollection(coll){
        const res = await axios.delete(
            await urls("notebook:collection"),
            {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                },
                data: {
                    project: project.value.id,
                    collection: coll.id,
                },
            },
        )
        const rd = res.data;
        if(rd.status){
            const dc = rd.deleted.length;
            if(rd.deleted.indexOf(collection.value?.id) > -1){
                emit("update:collection", null);
                // collection.value = null;
                // window.location = await urls("notebook:project", [project.value.id])
            }
            for(const di of rd.deleted){
                delete collectionMap[di];
            }
            initCollections();

            Notify.create({
                message: `Collection ${coll.name}${dc > 1 ? ` and ${dc - 1} sub-collection(s)` : ''} deleted`,
                type: "positive",
            })
            
        }
        else{
            Notify.create({
                message: rd.message,
                type: "negative",
            });
        }
    }

    return {
        collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap, addCollection,
        updateCollectionTree, getCollectionParents, addCollectionTree, fetchCollectionTree, moveColection,
        renameColection, deleteCollection, initCollections, projectSummary, rootCollection,
        addNewCol, newColName, newColTags, newColConfirm, addCollection, collectionCount, sortColections,
    }

}
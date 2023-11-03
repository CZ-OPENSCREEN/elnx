import {ref, computed, reactive} from "vue";
import axios from "axios";
import {urls, DefaultDict, hasKey} from "@screenx/core/utils";


export default function(project, collectionId){
    const collectionMap = reactive({});
    const coll2children = new DefaultDict(Array);
    const nodesExpanded = ref([]);
    // const child2parent = {};
    const nodes = ref(null);

    const colId = ref(collectionId.value);
    const collection = computed({
        get(){
            return collectionMap[colId.value] || null;
        },
        set(val){
            colId.value = val;
        }
    });
    // const id2node = reactive({});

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
        )).data.collections;

    }

    (async function(){
        const tree = [];
        const collections = await getCollections(collectionId.value || 0);

        for(const c of collections){
            collectionMap[c.id] = c;
            if(c.is_root_node){
                tree.push(c);
            }
            if(c.parent_id){
                coll2children[c.parent_id].push(c.id);
                // child2parent[c.id] = c.parent_id || null;
            }
        }
        

        for(const r of tree){
            addChildren(r);
        }

        nodes.value = tree;

        if(collection.value){
            // collection.value = collectionMap[colId.value];
            // let parent = child2parent[collection.value.id];
            let parent = collectionMap[collection.value.id];
            while(parent){
                nodesExpanded.value.push(parent);
                // parent = child2parent[parent];
                parent = collectionMap[parent.parent_id];
            }
        }
    }());



    function addChildren(n){
        // console.log(n);
        // id2node[n.id] = n;
        if(hasKey(coll2children, n.id)){
            // nodesExpanded.value.push(n.id);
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

    // const collection = ref(null);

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
        const colls = await getCollections(colId, false);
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
        if(coll.parent_id){
            const parent = collectionMap[coll.parent_id];
            replaceCollection(parent.children, coll, false);
        }
        else{
            replaceCollection(nodes, coll);
        }
    }

    function addCollectionTree(coll){
        collectionMap[coll.id] = coll;
        if(coll.parent_id){
            parent = collectionMap[coll.parent_id];
            if(!parent.children){
                parent.children = [];
            }
            parent.children.push(coll);
            if(nodesExpanded.value.indexOf(parent.id) < 0){
                nodesExpanded.value.push(parent.id);
            }
        }
        else{
            nodes.value.push(coll);
        }
    }

    const selectedNode = ref(colId.value || null);
    // const treeRef = ref(null);

    function getCollectionParents(){
        let cc = collection.value;
        let res = [];
        if(cc){
            while(cc.parent_id){
                // cc = id2node[cc.parent_id];
                cc = collectionMap[cc.parent_id];
                res.unshift(cc);
            }
        }
        return res;
    }

    return {
        collection, nodes, nodesExpanded, getChildren, selectedNode, collectionMap,
        updateCollectionTree, getCollectionParents, addCollectionTree, fetchCollectionTree, // treeRef, 
    }

}
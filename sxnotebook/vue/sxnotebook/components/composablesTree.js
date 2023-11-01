import {ref, computed, reactive} from "vue";
import axios from "axios";
import {urls, DefaultDict, hasKey} from "@screenx/core/utils";


export default function(collections, collectionId){
    const tree = [];
    const collectionMap = reactive({});
    const coll2children = new DefaultDict(Array);
    const nodesExpanded = ref([]);
    const child2parent = {};
    for(const c of collections.value){
        collectionMap[c.id] = c;
        if(c.is_root_node){
            tree.push(c);
        }
        if(c.parent_id){
            coll2children[c.parent_id].push(c.id);
            child2parent[c.id] = c.parent_id || null;
        }
    }
    
    const id2node = {};

    function addChildren(n){
        id2node[n.id] = n;
        if(hasKey(coll2children, n.id)){
            // nodesExpanded.value.push(n.id);
            n.children = [];
            for(const child_id of coll2children[n.id]){
                const child = collectionMap[child_id];
                addChildren(child);
                n.children.push(child);
            }
        }
        else if(!n.is_leaf_node){
            n.lazy = true;
        }
        return n;
    }

    for(const r of tree){
        addChildren(r);
    }

    const nodes = ref(tree);

    async function getChildren({done, key}){
        const res = (await axios.get(await urls("notebook:get-child-collections", [key]))).data;
        for(const c of res.collections){
            addChildren(c);
            collectionMap[c.id] = c;
        }
        return done(res.collections);
    }


    // const collection = ref(null);
    const colId = ref(collectionId.value);
    const collection = computed({
        get(){
            return collectionMap[colId.value] || null;
        },
        set(val){
            colId.value = val;
        }
    });

    if(collection.value){
        // collection.value = collectionMap[colId.value];
        let parent = child2parent[collection.value.id];
        while(parent){
            nodesExpanded.value.push(parent);
            parent = child2parent[parent];
        }
    }

    function replaceCollection(array, col, root=true){
        for(let i=0; i<(root ? array.value : array).length; i++){
            const c = (root ? array.value : array)[i];
            if(c.id == col.id){
                (root ? array.value : array)[i] = col;
            }
        }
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
        // if(collection.value && collection.value.id == coll.id){
        //     collection.value = collectionMap[coll.id];
        // }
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
                cc = id2node[cc.parent_id];
                res.unshift(cc);
            }
        }
        return res;
    }

    return {
        collection, nodes, nodesExpanded, getChildren, selectedNode, id2node, collectionMap,
        updateCollectionTree, getCollectionParents, addCollectionTree // treeRef, 
    }

}
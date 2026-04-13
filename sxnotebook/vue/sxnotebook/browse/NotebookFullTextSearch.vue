<template>
    <div class="q-pa-sm">
        <notebook-search :project="null" @search-select="search"></notebook-search>
    </div>
</template>

<script setup>
    import {ref, inject} from "vue"
    import NotebookSearch from "../components/NotebookSearch.vue"

    const cfg = inject("browseCfg")

    async function search(r){
        console.log(arguments);
        debugger
        async function handle(){
            const recRef = recordRefs.value.find(ref=>ref.rec.id == r.rec_id);
            const el = recRef.$el;
            const sc = getScrollTarget(el);
            // let offset = el.offsetTop;
            function scroll(){
                return new Promise(function(resolve){
                    setTimeout(function(){
                        setVerticalScrollPosition(sc, el.offsetTop);
                        setTimeout(resolve, 50)
                        // resolve();
                    }, 50);
                })
            }

            // we gotta iterate because of the lazy loaded images above
            const diffs = []
            let diff = Math.abs(sc.pageYOffset - el.offsetTop);
            while(diff > 10){
                await scroll();
                diff = Math.abs(sc.pageYOffset - el.offsetTop);
                diffs.push(diff);
                if(
                    diffs.length > 2 &&
                    Math.abs(diffs[diffs.length - 2] - diff) < 10 &&
                    Math.abs(diffs[diffs.length - 3] - diff) < 10
                ){
                    break;
                }
                if(diffs.length > 10){
                    break;
                }
            }
            if(!r.latest){
                recRef.showVersion(r.version_id);
            }
        }
        if(r.constructor === Number){
            r = await getRecords([r])[0];
        }
        let delSwitch = false;
        if(r.deleted && !showDeleted.value){
            showDeleted.value = true;
            delSwitch = true;
        }
        const collectionMap = collections.value.collectionMap;
        if(r.collection_id && !hasKey(collectionMap, r.collection_id)){
            await fetchCollectionTree(r.collection_id);
            let c = collectionMap[r.collection_id];
            const toExpand = [];
            const expanded = new Set([...nodesExpanded.value]);
            while(c){
                const pid = c.parent_id;
                if(pid && !expanded.has(pid)){
                    toExpand.push(pid);
                    c = collectionMap[pid];
                }
                else{
                    break;
                }
            }
            nodesExpanded.value.push(...toExpand);
        }
        const coll = collection.value;
        const pr = recPage(r.rec_id);
        if(r.collection_id == collection.value?.id && !delSwitch && pr == page.value && !record.value){
            await nextTick();
            handle();
        }
        else{
            await setCollection(r.collection_id);
            await getRecIds(true);
            page.value = recPage(r.rec_id);
            const timeout = setTimeout(function(){ // backup
                handle();
                recWatch();
            }, 500);
            const recWatch = watch(recordRefs, async function(val){
                recWatch();
                await nextTick();
                handle();
                clearTimeout(timeout);
            }, {deep: true});
            records.value = await getRecords();
        }
    }

</script>

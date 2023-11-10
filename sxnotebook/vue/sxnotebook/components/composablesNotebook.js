import axios from "axios";
import {ref, nextTick, computed} from "vue";
import {Cookies, Notify, Dialog, Loading, scroll} from "quasar";
import {urls, hasKey} from "@screenx/core/utils";

const { getScrollTarget, setVerticalScrollPosition } = scroll;


export default function(
    project, collection, records, concept, hasConcept, addRecord, collectionMap,
    recDefaults, addCollectionTree, updateCollectionTree, postGetRecords, jumpToRec,
    recPage, page
){
    async function checkConcept(rec=null, openRec=true){
        const params = {};
        if(rec){
            params["record"] = rec.id;
        }
        else{
            params.project = project.value.id;
            params.collection = collection.value?.id;
        }
        const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
        if(openRec){
            concept.value = res.result;
            addRecord.value = rec || true;
        }
        return res.result;
    }

    async function _recSign(rec){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("project", project.value.id);
        fd.set("record", rec === true ? -1 : rec.id);
        if(collection.value){
            fd.set("collection", collection.value.id);
        }
        const res = (await axios.post(await urls("notebook:sign"), fd)).data;
        if(res.reload){
            window.location.reload();
        }
        else{
            rec.latest = res.object;
            if(res.signed){
                project.value.signed = res.signed;
            }
        }

    }

    async function recSign(rec){
        if(rec === true){
            const res = (await axios.get(await urls("notebook:sign"), {
                params: {
                    project: project.value.id,
                    collection: collection.value?.id,
                }
            })).data;
            if(res.count > 0){
                Dialog.create({
                    title: "Signiture confirmation",
                    message: `You are about to sign ${res.count} record(s). Do you wish to proceed?`,
                    cancel: true,
                }).onOk(function(){
                    _recSign(rec);
                });
            }
            else{
                Notify.create({
                    message: "Nothing to sign",
                    type: "warning",
                });
            }
        }
        else{
            _recSign(rec);
        }
    }

    function addCollection(){
        Dialog.create({
            title: `Add new collection to ${collection.value ? collection.value.name : project.value.name}`,
            prompt: {
                model: "",
                type: "text",
                label: "Collection name",
                isValid: val=>val.length > 2,
            },
            cancel: true,
        }).onOk(async function(name){
            const fd = new FormData();
            fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
            fd.set("name", name);
            fd.set("project", project.value.id);
            if(collection.value){
                fd.set("collection", collection.value.id);
            }
            const res = (await axios.post(
                await urls("notebook:add-collection"),
                fd
            )).data;
            if(res.status){
                addCollectionTree(res.object);
                collection.value = res.object.id;

                // setCollection(res.object.id);
                // window.location = res.object.url;
            }
            else if(res.message){
                Notify.create({
                    message: res.message,
                    type: "negative",
                });
            }
        });
    }

    function handleConcept(added, revision, coll=null){
        if(coll){
            updateCollectionTree(coll);
        }
        if(revision){
            revision.has_concept = added;
        }
        else{
            if(collection.value){
                collection.value.has_concept[0] = added;
            }
            else{
                hasConcept.value = added;
            }
        }
    }


    const grParams = computed(function(){
        const args = {project: project.value.id};
        if(collection.value){
            args.collection = collection.value.id;
        }
        return args;
    });

    async function getRecords(ids){
        const res = await axios.get(
            await urls("notebook:get-records", [], grParams.value),
            {
                params: {
                    ids
                }
            }
        );
        return res.data.results;
    }

    async function getRecIds(){
        return (await axios.get(
            await urls("notebook:get-record-ids", [], grParams.value)
        )).data.ids;
    }

    const timelineEntryRefs = ref(null);
    const recordRefs = ref(null);
    async function search(r){
        function handle(){
            let rec_idx;
            for(let i=0; i<records.value.length; i++){
                if(r.rec_id == records.value[i].id){
                    rec_idx = i;
                    break;
                }
            }
            const el = timelineEntryRefs.value[rec_idx].$el;
            const sc = getScrollTarget(el);
            const offset = el.offsetTop;
            setVerticalScrollPosition(sc, offset);
            if(!r.latest){
                const recInst = recordRefs.value[rec_idx].getVersion(r.version_id);
            }
        }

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

        if(r.collection_id == collection.value?.id){
            const pr = recPage(r.rec_id);
            if(pr == page.value){
                await nextTick();
                handle();
            }
            else{
                page.value = pr;
                postGetRecords.push(handle);    
            }
        }
        else{
            postGetRecords.push(handle);
            jumpToRec.value =  r.rec_id;
            collection.value = r.collection_id || null;
        }
    }


    const importRef = ref(null);
    async function importChanged(val){
        const files = importRef.value.files;
        if(files.length){
            const fd = new FormData();
            fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
            fd.set("file", files[0]);
            Loading.show({
                delay: 200,
                message: "Processing MHTML file..."
            })
            const res = (await axios.post(await urls("notebook:import"), fd)).data;
            if(res.status){
                if(await checkConcept(null, false)){
                    Notify.create({
                        message: "Cannot import content if concept is present",
                        type: "negative"
                    });
                }
                else{
                    recDefaults.value = res.values;
                    addRecord.value = true;
                }
            }
            else{
                Notify.create({
                    message: res.message,
                    type: "negative",
                });
            }
            importRef.value.value = null;
        }
        Loading.hide();
    }

    return {
        checkConcept, recSign, addCollection, handleConcept, getRecords, search, importChanged,
        importRef, timelineEntryRefs, recordRefs, getRecIds
    }
}
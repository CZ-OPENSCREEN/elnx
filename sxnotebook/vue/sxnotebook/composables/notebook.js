import axios from "axios";
import {ref, nextTick, computed, reactive, watch, inject} from "vue";
import {Cookies, Notify, Dialog, Loading, scroll} from "quasar";
import {urls, hasKey, keySort, safeHtml, deepFreeze} from "@screenx/core/utils.js";
import {locKey} from "./form.js";
import RecordMoveConfirmDialog from "../components/RecordMoveConfirmDialog.vue";

const { getScrollTarget, setVerticalScrollPosition } = scroll;


export async function moveRecords(ids, collection, project){
    const {promise, resolve, reject} = Promise.withResolvers()
    if(ids.length){
        Dialog.create({
            component: RecordMoveConfirmDialog,
            componentProps: { ids, collection, project: project.value, }
        }).onOk(async function(nextAction){
            try {
                const fd = new FormData();
                fd.set("project", project.value.id);
                if(collection){
                    fd.set("collection", collection.id);
                }
                fd.set("ids", JSON.stringify(ids));
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));

                const res = (await axios.post(await urls("notebook:move-records"), fd)).data;
                if(res.status){
                    resolve({ nextAction })
                }
                else{
                    reject(res.message)
                    Notify.create({
                        message: res.message,
                        status: "negative",
                    });
                }
            } catch (e) {
                reject(e)
            }
        }).onCancel(() => {
            reject('Dialog cancelled')
        });

    }
    else{
        Notify.create({
            message: "No records selected",
            type: "warning",
        });
        reject("No record")
    }
    return promise
}


export async function checkConceptCore(params, user, forceUnlock=false, takeOver=false){
    const res = (
        await axios.get(
            await urls("notebook:get-concept"),
            {
                params: {
                    ...params,
                    force_unlock: forceUnlock ? "1" : undefined,
                    take_over: takeOver ? "1" : undefined,
                }
            }
        )
    ).data;
    if(res.lock){
        if(forceUnlock === null){
            return res;
        }
        // if(res.lock.edit){
        //     Notify.create({
        //         message: `A revision concept was already created for this record by: ${res.lock.user}`,
        //         type: "warning",
        //     });
        //     return;
        // }
        if(user.pk == res.lock.user_id){
            return new Promise(function(resolve){
                Dialog.create({
                    title: "Unlock Record",
                    message: "This record was locked by you. Are you sure you want to unlock this record?",
                    ok: "Unlock",
                    cancel: true,
                }).onOk(async () => {
                    resolve(await checkConceptCore(params, user, true));
                }).onCancel(()=>{
                    resolve(null);
                });
            });
        }
        Notify.create({
            message: `This record is currently locked by user: ${res.lock.user}`,
            type: "warning",
        });
        return;
    }
    else if(res.result && res.result.user.pk != user.pk && !forceUnlock){
        return new Promise(function(resolve){
            Dialog.create({
                title: "Edit someone else's concept",
                message: `This record already has a revision concept created by ${res.result.user.fullname}. Do you want to save the changes and create new concept?`,
                ok: "Edit",
                cancel: true,
            }).onOk(async () => {
                const res = await checkConceptCore(params, user, false, true)
                if(res.status){
                    res.refresh = true;
                    // refreshRecord({id: params.record});
                }
                resolve(res);
            }).onCancel(()=>{
                resolve(null);
            });
        });
    }
    return res;
}


export default function(
    project, collections, recIds, hasConcept,
    recDefaults, page, onPage, idsPage, record, recordVersion, projectSummary, rootCollection
){
    const user = inject("user");
    const recCache = reactive(new Map());
    const records = computed({
        get(){
            const res = [];
            for(const id of idsPage.value){
                if(recCache.has(id)){
                    res.push(recCache.get(id));
                }
            }
            return res;
        },
        set(objs){
            for(const obj of objs){
                recCache.set(obj.id, obj);
            }
            const idset = new Set(idsPage.value);
            for(const cv of recCache.keys()){
                if(!idset.has(cv)){
                    recCache.delete(cv);
                }
            }
        }
    })
    const addRecord = ref(false);
    const concept = ref(null);
    const conceptScrollTo = ref(null);
    const conceptChecked = ref(null);

    function updateConcept(value, revision, coll=null /*proj=null*/){
        if(coll){
            collections.value.updateCollectionTree(coll);
        }
        if(revision){
            recCache.get(revision.id).has_concept = value ? true : false;;
            // revision.has_concept = value ? true : false;
        }
        concept.value = deepFreeze(value)
    }
    function recPage(id){
        // on which page the record if `id` is
        const idx = recIds.value.indexOf(id);
        return Math.floor(idx / onPage.value + 1);
    }

    function _setCollection(val){
        recMove.value = false;
        recSelected.value = [];
        record.value = null;
        recordVersion.value = null;
        page.value = 1;
        if(collections.value){
            collections.value.collection = val;
        }
    }

    async function _collectionHistory(){
        window.history.pushState(
            {collection: collection.value?.id || null}, null,
            collection.value ? collection.value.url : await urls("notebook:project", [project.value.id])
        );
    }

    const collection = computed({
        get(){
            if(collections.value){
                return collections.value.collection;
            }
            return false;
        },
        set(val){
            _setCollection(val);
        }
    });


    const _col = ref(null);
    const _rec = ref(null);
    const {getLock} = locKey(project, _col, _rec);

    async function checkConcept(rec=null, openRec=true, evt=null, forceUnlock=false){
        const lock = getLock();
        const params = {};
        if(rec){
            params.record = rec.id;
            _col.value = collections.value.collectionMap[rec.collection]
            _rec.value = rec;
        }
        else{
            params.project = project.value.id;
            params.collection = collection.value?.id;
            _col.value = collection.value;
        }
        if(lock){
            params.lock = lock;
        }
        if(forceUnlock){
            params.force_unlock = true;
        }

        // const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
        // conceptChecked.value = res.time;
        // if(res.lock){
        //     if(res.lock.edit){
        //         Notify.create({
        //             message: `A revision concept was already created for this record by: ${res.lock.user}`,
        //             type: "warning",
        //         });
        //         return;
        //     }
        //     if(user.pk == res.lock.user_id){
        //         let uc;
        //         Dialog.create({
        //             title: "Unlock Record",
        //             message: "This record was locked by you. Are you sure you want to unlock this record?",
        //             ok: "Unlock"
        //             cancel: true,
        //         }).onOk(() => {
        //             uc = checkConcept(rec, openRec, evt, true);
        //         });
        //         if(uc){
        //             return uc;
        //         }
        //         return;
        //     }
        //     Notify.create({
        //         message: `This record is currently locked by user: ${res.lock.user}`,
        //         type: "warning",
        //     });
        //     return;
        // }

        const res = await checkConceptCore(params, user);
        if(!res){
            return;
        }
        if(res.status === false){
            if(res.message){
                Notify.create({
                    message: res.message,
                    type: "negative",
                });
            }
            return;
        }
        if(res.refresh){
            refreshRecord(rec);
        }
        conceptChecked.value = res.time;

        if(openRec){
            if(evt){
                const indexArray = [];
                let ce = evt.target;
                for(;;){
                    if(ce === null || (ce && ce.classList.contains("timeline-record-content"))){
                        break;
                    }

                    let psc = 0;
                    for(;;){
                        if(ce.previousElementSibling){
                            ce = ce.previousElementSibling;
                            psc++;
                        }
                        else{
                            ce = ce.parentElement;
                            indexArray.unshift(psc);
                            break;
                        }
                    }
                }

                const parent = evt.target.closest('.timeline-record-content')
                evt.target.classList.add("scroll-to-target");
                const tagMatches = parent.querySelectorAll(evt.target.tagName);
                let targetIndex = null;

                for(let i = 0; i < tagMatches.length; i++){
                    let el = tagMatches[i];
                    if(el.classList.contains("scroll-to-target")){
                        targetIndex = i;
                        el.classList.remove("scroll-to-target");
                        break
                    }
                }
                conceptScrollTo.value = {
                    target: evt.target,
                    targetIndex: targetIndex,
                    targetCount: tagMatches.length,
                    elementIndexPath: indexArray,
                    pxGuess: evt.clientY - parent.getBoundingClientRect().top
                };
            }
            else{
                conceptScrollTo.value = null;
            }

            concept.value = deepFreeze(res.result);
            addRecord.value = rec ? deepFreeze(res.record) : true;
        }
        return res.result;
    }

    async function _recApprove(rec){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("project", project.value.id);
        fd.set("record", rec === true ? -1 : rec.id);
        fd.set("currentCollection", currentCollectionRecord.value ? "1" : "0");
        if(collection.value){
            fd.set("collection", collection.value.id);
        }
        const res = (await axios.post(await urls("notebook:approve"), fd)).data;
        if(res.object){
            rec.latest = res.object;
        }
        else{
            records.value = await getRecords(recIds.value, true);
            if(res.count){
                Notify.create({
                    message: `${res.count} record(s) approved`,
                    type: "positive",
                });
            }
            else{
                Notify.create({
                    message: "Nothing to approve",
                    type: "warning",
                });
            }
        }
        if(res.approved){
            project.value.approved = res.approved;
        }
        collections.value.initCollections();

    }

    async function recApprove(rec){
        if(rec === true){
            const res = (await axios.get(await urls("notebook:approve"), {
                params: {
                    project: project.value.id,
                    collection: collection.value?.id,
                    currentCollection: currentCollectionRecord.value ? "1" : "0",
                }
            })).data;
            if(res.count > 0){
                Dialog.create({
                    title: "Approval confirmation",
                    message: `You are about to approve ${res.count} record(s). Do you wish to proceed?`,
                    cancel: true,
                }).onOk(function(){
                    _recApprove(rec);
                });
            }
            else{
                Notify.create({
                    message: "Nothing to approve",
                    type: "warning",
                });
            }
        }
        else{
            _recApprove(rec);
        }
    }

    const grParams = computed(function(){
        const args = {project: project.value.id};
        const collection = collections.value.collection;
        // console.log(collections.value.collection);
        if(collection){
            args.collection = collection.id;
        }
        return args;
    });

    async function getRecords(ids, force=false){
        let rdids;

        const iids = ids || idsPage.value;
        if(force){
            rdids = iids;
        }
        else{
            rdids = iids.filter(i=>!recCache.has(i));
        }
        if(!rdids.length){
            return [];
        }
        const res = await axios.get(
            await urls("notebook:get-records", [], grParams.value),
            {
                params: {
                    ids: rdids
                }
            }
        );
        return res.data.results;
    }

    const currentCollectionRecord = ref(false);
    const highlightedCollections = ref({});

    async function getRecIds(set=false){
        const ret = (await axios.get(
            await urls("notebook:get-record-ids", [], grParams.value),
            {
                params: {
                    deleted: showDeleted.value ? 1 : 0,
                    tags: tagFilters.value.size ? JSON.stringify([...tagFilters.value]): null,
                    currentCollection: currentCollectionRecord.value ? "1" : "0",
                    person: personFilter.value?.id || null,
                    sortBy: sortBy.value,
                }
            }
        )).data.ids;
        if(set){
            recIds.value = ret;
            await updateHighlightedCollections(ret);
        }
        return ret;
    }

    async function updateHighlightedCollections(recordIds){
        if(!hasActiveFilters()){
            highlightedCollections.value = {};
            return;
        }

        const res = await axios.get(
            await urls("notebook:get-record-collection-ids", [], grParams.value),
            {
                params: {
                    'ids[]': recordIds
                }
            }
        );
        highlightedCollections.value = res.data.collection_counts || {};
    }

    function hasActiveFilters(){
        const hasPersonFilter = personFilter.value !== null;
        const hasTagFilter = tagFilters.value.size > 0;
        if (hasPersonFilter || hasTagFilter)
            return true;
        return false;
    }

    watch(currentCollectionRecord, function(){
        getRecIds(true);
    });

    const recordRefs = ref(null);
    async function search(r){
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


    // const importRef = ref(null);
    // async function importChanged(val){
    //     const files = importRef.value.files;
    //     if(files.length){
    //         const fd = new FormData();
    //         fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
    //         fd.set("file", files[0]);
    //         Loading.show({
    //             delay: 200,
    //             message: "Processing MHTML file..."
    //         })
    //         const res = (await axios.post(await urls("notebook:import"), fd)).data;
    //         if(res.status){
    //             if(await checkConcept(null, false)){
    //                 Notify.create({
    //                     message: "Cannot import content if concept is present",
    //                     type: "negative"
    //                 });
    //             }
    //             else{
    //                 recDefaults.value = res.values;
    //                 addRecord.value = true;
    //             }
    //         }
    //         else{
    //             Notify.create({
    //                 message: res.message,
    //                 type: "negative",
    //             });
    //         }
    //         importRef.value.value = null;
    //     }
    //     Loading.hide();
    // }

    async function _moveRecords(ids, collection){
        const result = await moveRecords(ids, collection, project)
        if (result.nextAction == 'finish') {
            recMove.value = false
            recSelected.value = []
        }
        await collections.value.initCollections();
        await getRecIds(true);
        for(const id of ids){
            recCache.delete(id);
        }
        await nextTick();
        const r = await getRecords();
        records.value = r;
    }

    function postSave(collection=null, proj=null, edited=null){
        getTags();
        if(collection){
            collections.value.updateCollectionTree(collection);
        }
        if(proj){
            collections.value.updateProjectSummary(proj);
        }
        if(edited){
            project.value.edited = edited;
        }
    }


    async function refreshRecord(rec){
        recCache.delete(rec.id);
        await nextTick();
        records.value = await getRecords();
    }


    async function recRevised(rec, ...args){
        // recCache.delete(rec.id);
        // await nextTick();
        // records.value = await getRecords();
        await refreshRecord(rec);
        postSave(...args);

        addRecord.value = false;
        Notify.create({
            message: "New revision of record added",
            type: "positive",
        });
    }

    async function recAdded(rec, ...args){
        // records.value.unshift(rec);
        // recIds.value.unshift(rec.id);
        await getRecIds(true);
        addRecord.value = false;
        // hasConcept.value = false;

        postSave(...args);

        Notify.create({
            message: "New record added",
            type: "positive",
        });
    }

    const editorFullscreen = ref(false);
    function recFormHide(){
        addRecord.value = false;
        editorFullscreen.value = false;
        recDefaults.value = null;
        concept.value = null;
    }

    const newRecConcept = computed(function(){
        if(collection.value){
            return collection.value.has_concept[0];
        }
        else{
            // return hasConcept.value;
            return rootCollection.value?.has_concept[0];
            // return projectSummary.value?.has_concept[0];
        }
    });

    const recMove = ref(false);
    const recSelected = ref([]);

    function selectRecord(id){
        // console.log(selSet.value);
        const idx = recSelected.value.indexOf(id);
        if(idx < 0){
            recSelected.value.push(id)
        }
        else{
            recSelected.value.splice(idx, 1);
        }
    }

    function handleSelectNode(n){
        if(recMove.value){
            if(n !== null){
                _moveRecords(recSelected.value, n == -1 ? null : collections.value.collectionMap[n]);
            }
        }
        else if(n){
            setCollection(n);
            // collection.value = n;
        }
    }

    let hbDef = window.localStorage.getItem("screenxNotebook.hideBody");
    let hbd = false;
    if(hbDef){
        try{
            hbDef = JSON.parse(hbDef);
            if(hbDef.constructor === Boolean){
                hbd = hbDef;
            }
        }
        catch(e){

        }
    }
    const hideBody = ref(hbd);
    const showBody = ref([]);

    function showBodyToggle(id){
        const idx = showBody.value.indexOf(id);
        if(idx < 0){
            showBody.value.push(id);
        }
        else{
            showBody.value.splice(idx, 1);
        }
    }

    async function deleteRecord(rec){
        const res = await axios.delete(
            await urls("notebook:record-delete", [rec.id]),
            {
                headers: {
                    "X-CSRFToken": Cookies.get("csrftoken"),
                }
            }
        );
        Notify.create({
            message: `Record ${rec.deleted ? 'restored' : 'hidden'}`,
            type: "positive",
        });
        recCache.delete(rec.id);
        await getRecIds(true);
        await nextTick();
        const r = await getRecords();
        records.value = r;
        collections.value.initCollections();
        getTags();
    }

    const showDeleted = ref(false);
    async function toggleDeleted(){
        showDeleted.value = !showDeleted.value;
        getTags();
        await getRecIds(true);
    }

    async function setCollection(id){
        if(!record.value){
            if(collection.value){
                if(id == collection.value.id){
                    return;
                }
            }
            else{
                if(id == -1){
                    return;
                }
            }
        }
        collection.value = id;
        _collectionHistory();
        await getRecIds(true);

    }

    const tags = ref([]);
    async function getTags(){
        const resp = await axios.get(
            await urls("tags"),
            {
                params: {
                    model: "sxnotebook.recordversion",
                    action: "autocomplete",
                    deleted: showDeleted.value,
                    filter: JSON.stringify({
                        latest: true, record__project: project.value.pk,
                        ...(showDeleted.value ? {} : {record__deleted__isnull: true})
                    })
                }
            }
        );
        const res = resp.data.tags;
        res.sort(keySort(function(v){
            return [-v.count, v.name];
        }))

        tags.value = res;
    }

    getTags();

    const tagFilters = ref(new Set());

    async function filterTag(t){
        if(t === null){
            tagFilters.value.clear()
        }
        else{
            if(tagFilters.value.has(t)){
               tagFilters.value.delete(t);
            }
            else{
                tagFilters.value.add(t);
            }
        }
        await getRecIds(true);
    }

    const personFilter = ref(null);

    async function filterPerson(person){
        if(person === null){
            personFilter.value = null;
        }
        else{
            personFilter.value = personFilter.value?.id === person.id ? null : person;
        }
        await getRecIds(true);
    }

    const sortBy = ref("default");

    watch(sortBy, function(){
        getRecIds(true);
    })

    return {
        checkConcept, recApprove, updateConcept, getRecords, search, /*importChanged,*/
        /*importRef,*/ recordRefs, getRecIds, collection, moveRecords: _moveRecords,
        records, addRecord, concept, conceptScrollTo,
        recRevised, recAdded, editorFullscreen, recFormHide, newRecConcept, recMove,
        recSelected, selectRecord, handleSelectNode, hideBody, showBody, showBodyToggle,
        recPage, deleteRecord, showDeleted, toggleDeleted, setCollection,
        tags, getTags, filterTag, tagFilters, currentCollectionRecord, sortBy,
        refreshRecord, filterPerson, personFilter, highlightedCollections, conceptChecked,
    }
}

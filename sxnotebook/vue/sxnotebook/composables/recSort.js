import {ref, computed} from "vue";
import {Dialog, Cookies, Notify} from "quasar";
import axios from "axios";
import {urls, keySort, safeHtml} from "@screenx/core/utils.js";


export default function(project, collection, emit){

    const recSort = ref(null);
    const recSortCheck = ref([]);
    const sortedBy = ref(null);
    const sortOrder = ref(false);
    const sortHistory = ref([]);
    const sortHistoryIdx = ref(0);

    function historyAdd(){
        if(sortHistoryIdx.value != 0){
            sortHistory.value.splice(0, sortHistoryIdx.value);
            sortHistoryIdx.value = 0;
        }
        sortHistory.value.unshift([...recSort.value]);
    }

    function historyBack(){
        if(sortHistoryIdx.value < sortHistory.value.length - 1){
            sortHistoryIdx.value++;
            recSort.value = sortHistory.value[sortHistoryIdx.value];
        }
    }

    function historyForth(){
        if(sortHistoryIdx.value > 0){
            sortHistoryIdx.value--;
            recSort.value = sortHistory.value[sortHistoryIdx.value];
        }
    }

    async function initCustomRecSort(){
        const params = [project.value.id];
        if(collection.value){
            params.push(collection.value.id);
        }
        const ids = (await axios.get(await urls("notebook:get-record-ids", params))).data.ids;
        let idx = 0;
        const id2idx = {};
        for(const id of ids){
            id2idx[id] = idx;
            idx++;
        }

        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        for(const id of ids){
            fd.append("ids[]", id);
        }
        // fd.set("ids[]", ids);
        fd.set("headers", "1");
        const recs = (await axios.post(await urls("notebook:get-records", [project.value.id]), fd)).data.results;
        recs.sort(keySort(r=>id2idx[r.id]));
        recSort.value = recs;
        
        recSortCheck.value = [];
        sortedBy.value = null;
        sortOrder.value = false;
        sortHistory.value = [[...recSort.value]];
        sortHistoryIdx.value = 0;
    }

    initCustomRecSort();

    function checkToggle(){
        if(recSortCheck.value.length < recSort.value.length){
            recSortCheck.value = recSort.value.map(r=>r.id);
        }
        else{
            recSortCheck.value = [];
        }
    }

    function removeFromSort(){
        const rset = new Set(recSortCheck.value);
        recSort.value = recSort.value.filter(r=>!rset.has(r.id));
        recSortCheck.value = [];
        historyAdd();
    }

    function sortColor(s){
        return s == sortedBy.value ? "sx-dark-green" : "primary";
    }

    function sortIcon(s){
        const alt = s == sortedBy.value && sortOrder.value ? "" : "-alt";
        return `far fa-sort-numeric-down${alt}`
    }

    const sort2key = {"created": "record_created", "modified": "created"}

    function _sort(){
        const ca = [...recSort.value];
        ca.sort(keySort(r=>{
            return r[sort2key[sortedBy.value]];
        }));
        if(sortOrder.value){
            ca.reverse();
        }
        recSort.value = ca;
        historyAdd();
    }

    function sortBy(n){
        if(n == sortedBy.value){
            sortOrder.value = !sortOrder.value;
        }
        else{
            sortedBy.value = n;
            sortOrder.value = false;
        }
        _sort();
    }

    function dragSort(){
        historyAdd();
    }

    const collectionName = computed(function(){
        return collection.value.is_root_node ? project.value.name : collection.value.name;
    });

    async function confirm(){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        for(const r of recSort.value){
            fd.append("ids[]", r.id)
        }

        const params = [project.value.id];
        if(collection.value){
            params.push(collection.value.id)
        }
        await axios.post(await urls("notebook:rec-sort", params), fd);
        Notify.create({
            message: safeHtml`Custom record sort set for collection <b>${collectionName.value}</b>`,
            html: true,
            type: "positive",
        });
        emit("sort");
    }

    function del(){
        Dialog.create({
            title: "Confirm delete custom sort",
            message: safeHtml`Are you sure you want to remove custom record sort in collection <b>${collectionName.value}</b>?`,
            html: true,
            cancel: true,
        }).onOk(async ()=>{
            const params = [project.value.id];
            if(collection.value){
                params.push(collection.value.id)
            }
            await axios.delete(
                await urls("notebook:rec-sort", params),
                {
                    headers: {
                        "X-CSRFToken": Cookies.get("csrftoken"),
                    }
                }
            );
            Notify.create({
                message: "Custom record sort deleted",
                type: "positive",
            });
            emit("sort");
        })
    }

    function move(element, where){
        const i = recSort.value.indexOf(element);
        const e = recSort.value.splice(i, 1)[0];
        switch(where){
            case "top":
                recSort.value.unshift(e);
                break;
            case "up":
                recSort.value.splice(i - 1, 0, e);
                break;
            case "down":
                recSort.value.splice(i + 1, 0, e);
                break;
            case "bottom":
                recSort.value.push(e);
                break;
        }
        historyAdd();

    }

    return {
        recSort, initCustomRecSort, recSortCheck, checkToggle, removeFromSort, sortColor, sortIcon,
        sortedBy, sortBy, sortHistory, sortHistoryIdx, historyBack, historyForth, dragSort, confirm,
        del, move
    }
}

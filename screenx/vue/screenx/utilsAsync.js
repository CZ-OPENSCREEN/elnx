import {ref, computed, watch} from "vue";
import {extend, Cookies} from 'quasar';
import axios from "axios";

import {urls, keySort, downloadUrl} from "@screenx/core/utils.js";

export function watchTask(task_id, settings=null, signal=null){
    /*
        settings: {
            interval: 500,  // how many miliseconds between checks
            progressive: true, // progressively prolong check interval
            prolongEvery: 5, // how many check before prolonging happens
            prolongMs: 500, // how many miliseconds to prolong the interval,
            intervalMax: 2000, // max interval value
            success: [], // additional success states
            fail: [], // additional fail states
            running: [], // additional running states
        }
    */
    const opts = extend({
            interval: 500,
            progressive: true,
            prolongEvery: 5,
            prolongMs: 500,
            intervalMax: 2000,
            success: [],
            fail: [],
            running: [],
    }, settings || {});
    const successStates = new Set(['SUCCESS', ...opts.success]);
    // note: PENDING should not happen, basically it means that the ID was not found
    const failedStates = new Set(['FAILURE', 'REVOKED', 'PENDING', ...opts.fail]);
    const runStates = new Set(['QUEUED', 'RECEIVED', 'STARTED', ...opts.running]);

    return new Promise(async function(resolve, reject){
        let c = 0;
        let delay = opts.interval;
        async function check(){
            c++;
            if(opts.progressive){
                if(c % opts.prolongEvery == 0){
                    delay = Math.min(delay + opts.prolongMs, opts.intervalMax);
                }
            }
            const resp = (await axios.get(await urls("get-task-status", [task_id]))).data;
            if(signal?.aborted){
                reject({aborted: true});
                return true;
            }
            else if(successStates.has(resp.status)){
                resolve({...resp.result, date: resp.date});
                return true;
            }
            else if(failedStates.has(resp.status)){
                reject(resp);
                return true;
            }
            else if(!runStates.has(resp.status)){
                reject({status: resp.status, error: "Unknown status"});
                return true;
            }
            return false;
        }

        function _check(){
            setTimeout(async function(){
                const chr = await check();
                if(!chr){
                    _check();
                }
            }, delay);
        }

        const chr = await check();
        if(!chr){
            _check();
        }

    });
}

export async function removeTask(taskId){
    await axios.delete(await urls("remove-async-task", [taskId]), {
        headers: {
            "X-CSRFToken": Cookies.get("csrftoken"),
        }
    });
}

const asyncTaks = ref({});
let init = false;
const dialog = ref(false);
const autoDownload = ref(window.localStorage.getItem("screenxAutoDownload") != "false")
watch(autoDownload, val => window.localStorage.setItem("screenxAutoDownload", "" + val))

export function asyncTasks(){
    function save(){
        const res = {};
        for(const taskId of Object.keys(asyncTaks.value)){
            const {date, name} = asyncTaks.value[taskId];
            res[taskId] = {date, name};
        }
        ls.setItem(lsKey, JSON.stringify(res));
    }

    const lsKey = "screenxAsyncTasks";
    
    const ls = window.localStorage;

    async function processAd(taskId, forceOpen){
        try{
            const {status, result, date} = (await axios.get(await urls("get-task-status", [taskId]))).data;
            const pdate = date ? new Date(date) : null;
            asyncTaks.value[taskId].date = pdate;
            switch(status){
                case "SUCCESS":
                    const {status, url, messages} = result;
                    asyncTaks.value[taskId].url = url;
                    asyncTaks.value[taskId].status = status !== undefined ? status : null;
                    asyncTaks.value[taskId].messages = messages || null;
                    asyncTaks.value[taskId].running = false;
                    break;
                case "FAILURE":
                    asyncTaks.value[taskId].running = false;
                    asyncTaks.value[taskId].status = false;
                    asyncTaks.value[taskId].messages = result.errors;
                    break;
                case "PENDING":
                    delete asyncTaks.value[taskId];
                    break;
                case "QUEUED":
                case "RECEIVED":
                case "STARTED":
                    asyncTaks.value[taskId].running = true;
                    watchTask(taskId).then(
                        function({url, status, messages, date}){
                            asyncTaks.value[taskId].running = false;
                            asyncTaks.value[taskId].url = url || null;
                            asyncTaks.value[taskId].status = status !== undefined ? status : null;
                            asyncTaks.value[taskId].messages = messages || null;
                            asyncTaks.value[taskId].date = date ? new Date(date) : null;
                            if(url && asyncTaks.value[taskId].new && autoDownload.value){
                                downloadUrl(url, asyncTaks.value[taskId])
                                asyncTaks.value[taskId].new = false
                            }
                            save();
                            if (!autoDownload.value) {
                                dialog.value = true;
                            }
                        },
                        function(res){
                            asyncTaks.value[taskId].running = false;
                        }
                    )
            }
            if(forceOpen && asyncTaks.value[taskId].running == false){
                dialog.value = true;
            }
        }   
        catch(e){
            delete asyncTaks.value[taskId];
            return;
        }

    }

    if(!init){
        const current = ls.getItem(lsKey);
        const ps = [];
        if(current){
            asyncTaks.value = JSON.parse(current);
            for(const taskId of Object.keys(asyncTaks.value)){
                asyncTaks.value[taskId].date = new Date(asyncTaks.value[taskId].date);
                ps.push(processAd(taskId, false));
            }
        }

        Promise.allSettled(ps).then(save);
        init = true;
    }


    const running = computed(function(){
        for(const ad of Object.values(asyncTaks.value)){
            if(ad.running){
                return true
            }
        }
        return false;
    });

    function add(taskId, name, forceOpen=true){
        asyncTaks.value[taskId] = {
            name, date: new Date(), new: true
        }
        processAd(taskId, forceOpen);
        save();
    }

    const taskList = computed(function(){
        const res = [];
        for(const taskId of Object.keys(asyncTaks.value)){
            res.push({
                taskId, ...asyncTaks.value[taskId]
            });
        }
        res.sort(keySort(t=>t.date, true));
        return res;
    });

    async function remove(taskId){
        // await axios.delete(await urls("remove-async-download", [taskId]), {
        //     headers: {
        //         "X-CSRFToken": Cookies.get("csrftoken"),
        //     }
        // });
        // delete asyncTaks.value[taskId];
        await removeTask(taskId);
        delete asyncTaks.value[taskId];
        save();
    }

    function markDownloaded(taskId) {
        asyncTaks.value[taskId].new = false
    }

    return {
        running, add, taskList, remove, dialog, autoDownload, markDownloaded
    }

}

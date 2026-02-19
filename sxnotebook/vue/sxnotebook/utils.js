import {Cookies} from "quasar";
import axios from "axios";
import {asyncTasks} from "@screenx/core/utilsAsync.js";
import {urls} from "@screenx/core/utils.js";

export async function archiveNotebooks(ids, format){
    const {add} = asyncTasks();
    const fd = new FormData();
    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
    fd.set("ids", ids.join(","));
    fd.set("format", format)
    const {async: taskId, name} = (await axios.post(await urls("notebooks:export"), fd)).data;
    add(taskId, name);
}

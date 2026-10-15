import axios from "axios";
import {safeHtml, urls} from "@screenx/core/utils.js";
import {extend, Cookies, Notify} from "quasar";
import {escapeHtml} from "@vue/shared"

const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

export function extractUUIDs(text){
    const res = new Set();
    for(const [uuid] of text.matchAll(uuid_re)){
        res.add(uuid);
    }
    return res;
}

const type2icon = new Map([
    ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "sym_o_table_view"],
    ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", "sym_o_article"],
    ["application/vnd.openxmlformats-officedocument.presentationml.presentation", "sym_o_slideshow"],
    ["text/csv", "sym_o_csv"],
    ["application/vnd.ms-excel", "sym_o_csv"],
    ["application/pdf", "sym_o_picture_as_pdf"],
    ["text/html", "sym_o_code"],
]);

const mt2icon = new Map([
    ["image", "sym_o_image"],
    ["video", "sym_o_videocam"],
])


export function fileType2icon(ft){   // namespace arg dropped (FA-era)
    let res;
    if(type2icon.has(ft)){
        res = type2icon.get(ft);
    }
    else{
        const mt = ft.split("/")[0];
        if(mt2icon.has(mt)){
            res = mt2icon.get(mt);
        }
    }
    return res || "sym_o_description";
}

export function getDefaultSettings(){
    return {
        paste: "ask",
    }
}

export async function getSettings(){
    const resp = await axios.get(await urls("settings"), {
        params: {
            key: "notebook.settings",
        }
    });
    return extend({}, getDefaultSettings(), resp.data);
}

export async function saveSettings(settings){
    const s = extend({}, getDefaultSettings(), settings);
    const fd = new FormData();
    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
    fd.set("key", "notebook.settings");
    fd.set("settings", JSON.stringify(s));
    await axios.post(await urls("settings"), fd);
    Notify.create({
        type: "positive",
        message: "User settings saved",
    })
    return s;
}


// export function getClipboardData(evt, ct=null){
//     console.log(ct);
//     if(evt.originalEvent && evt.originalEvent.clipboardData.getData){
//         return evt.originalEvent.clipboardData.getData(ct);
//         // editorRef.value.runCmd('insertText', text);
//     }
//     else if(evt.clipboardData && evt.clipboardData.getData){
//         console.log(evt.clipboardData.getData(ct));
//         return evt.clipboardData.getData(ct);
//         // editorRef.value.runCmd('insertText', text);
//     }
//     else if(window.clipboardData && window.clipboardData.getData){
//         return window.clipboardData.getData(ct);
//         // if(!onPasteStripFormattingIEPaste){
//         //     onPasteStripFormattingIEPaste = true
//         // // editorRef.value.runCmd('ms-pasteTextOnly', text)
//         // }
//         // onPasteStripFormattingIEPaste = false
//     }
// }


/** @param {{highlighted: string[], other: string[]}[] | null} results
  * @returns {string} */
export function searchResultHighlight(results) {
    return results?.map(f =>
        f.other?.map((s, i) =>
            f.highlighted[i] ? safeHtml`${s}<span class='highlight'>${f.highlighted[i]}</span>`
                             : escapeHtml(s)
        ).join('')
    ).join(' … ') ?? ''
}

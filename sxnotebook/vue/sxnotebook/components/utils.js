const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

export function extractUUIDs(text){
    const res = new Set();
    for(const [uuid] of text.matchAll(uuid_re)){
        res.add(uuid);
    }
    return res;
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

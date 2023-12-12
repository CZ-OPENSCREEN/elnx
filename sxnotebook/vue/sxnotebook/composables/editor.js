import {ref, computed} from "vue";

export const formatting = {
    label: "Formatting",
    tip: "Formatting",
    icon: "fa fa-heading",
    list: 'no-icons',
    options: [
        'p',
        'h1',
        'h2',
        'h3',
        'h4',
        'h5',
        'h6',
        'code'
    ]
};

export const fontSize = {
    label: "Font size",
    tip: "Font size",
    icon: "fa fa-text-size",
    fixedLabel: true,
    fixedIcon: true,
    list: 'no-icons',
    options: [
        'size-1',
        'size-2',
        'size-3',
        'size-4',
        'size-5',
        'size-6',
        'size-7'
    ]
};

export default function(recFiles, editor){
    const imgFiles = computed(function(){
        const res = [];
        for(const f of recFiles.value){
            if(f.type.split("/")[0] == "image"){
                res.push(f)
            }
        }
        return res;
    });

    const fileInsertDialog = ref(false);

    const texIcon = require("../assets/img/Antu_TeX_logo.svg");
    const texEdit = ref(false);
    function insertTex(src){
        const e = editor.value;
        e.caret.restore()
        e.runCmd("insertHTML", `<img src='${src}'>`);
        e.focus();
        texEdit.value = false;
    }
    
    const editorDefinitions = {
        // 'fullscreen': {icon: "fa fa-expand"},
        'insertImage': {
            icon: 'fa fa-file-image',
            tip: 'Insert image',
            handler(){fileInsertDialog.value = true},
            disable(){
                return imgFiles.value.length == 0;
            }
        },
        'insertTex': {
            icon: `img:${texIcon}`,
            tip: "insert TeX formatted fomrula",
            handler(){
                texEdit.value = true;
            }
        }
        // 'editDrawing': {
        //     icon: "fa fa-file-edit",
        //     tip: "Edit drawing",
        //     disable({caret}){
        //         // if(caret.range){
        //         //     window.__start = caret.range.startContainer;
        //         // }
        //         // console.log(caret.range);
        //     }
        // },
    }

    const textColor = ref("#FF0000");
    const hColor = ref("#f5f500");

    function _set(cmd, val){
        const e = editor.value;
        e.caret.restore()
        e.runCmd(cmd, val);
        e.focus();
    }

    function setColor(c=null){
        _set("foreColor", c || textColor.value)
    }

    function setHighlight(c=null){
        _set("hiliteColor", c || hColor.value);
    }


    return  {
        imgFiles, editorDefinitions, fileInsertDialog, textColor, hColor, setColor, setHighlight, texEdit, insertTex
    }
}
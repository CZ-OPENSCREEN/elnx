import {ref, computed, nextTick} from "vue";
import {Notify, Cookies} from "quasar";
import axios from "axios";
import {safeHtml} from "@screenx/core/utils.js";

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

export default function(recFiles, editor, rf){
    const imgFiles = computed(function(){
        const res = [];
        for(const f of recFiles.value){
            if(f.type.split("/")[0] == "image" && f.thumbnails){
                res.push(f)
            }
        }
        return res;
    });

    const fileInsertDialog = ref(false);

    const texIcon = require("../assets/img/Antu_TeX_logo.svg");
    const texEdit = ref(false);
    const texInitValue = ref("");
    const imgMenu = ref(null);


    function insertHtml(val){
        const e = editor.value;
        e.caret.restore()
        e.runCmd("insertHTML", val);
        e.focus();
    }

    /** @param {string} tex
      * @param {string} src */
    function insertTex(tex, src){
        const alt = "$" + tex + "$"
        if(imgMenu.value){
            imgMenu.value.src = src;
            imgMenu.value.alt = alt
            editor.value.save();
        }
        else{
            editor.value.runCmd("insertHTML", safeHtml`<img class="TeXFormula" src='${src}' alt='${alt}'>`)
            // insertHtml(`<img class="TeXFormula" src='${src}'>`);
        }
        imgMenu.value = null;
        texEdit.value = false;
    }

    function insertImageDialog(){
        if(imgFiles.value.length == 0){
            Notify.create({
                message: "No images uploaded",
                type:"info",
            });
        }
        else{
            fileInsertDialog.value = true;

        }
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
                texInitValue.value = "";
                texEdit.value = true;
            }
        },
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


    const imgWidth = ref(100);
    // const resizetarget = ref(null);
    const imgMenuRef = ref(null);
    async function imgMenuCheck(event){
        if(event.target.tagName == "IMG"){
            // resizetarget.value = event.target;
            event.preventDefault();
            imgMenu.value = event.target;
            await nextTick();
            imgMenuRef.value.show(event);
            const i = imgMenu.value;
            imgWidth.value = parseInt((i.width / i.naturalWidth) * 100)
        }
    }

    function imgResize(val){
        const i = imgMenu.value;

        i.style.width = `${(val / 100) * i.naturalWidth}px`;
        i.style.height = `${(val / 100) * i.naturalHeight}px`;
    }

    function resizeRevert(){
        imgMenu.value.style.width = null;
        imgMenu.value.style.height = null;
    }

    function imgMenuHide(){
        rf.fields.text["onUpdate:modelValue"](editor.value.getContentEl().getInnerHTML());
        imgMenu.value = null;
        rf.saveConcept();
    }

    function imgWrap(side=null){
        imgMenu.value.style.float = side || "";
    }

    async function editTex(){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        const res = await axios.post(imgMenu.value.src, fd);
        texInitValue.value = res.data.tex;
        texEdit.value = true;
        // Notify.create({
        //     message: "To be done",
        //     type: "info",
        // })
    }


    function handleDblClick(evt){
        const target = event.target;
        if(target.tagName == "IMG" && target.classList.contains('TeXFormula')){
            imgMenu.value = target;
            editTex();
        }
    }


    function closeTex(){
        imgMenu.value = null;
        texInitValue.value = '';
    }

    function openTex(node=null){
        imgMenu.value = node;
        if(node){
            editTex();
        }
        else{
            texEdit.value = true;
        }
    }


    return  {
        imgFiles, editorDefinitions, fileInsertDialog, textColor, hColor, setColor, setHighlight, texEdit, insertTex, handleDblClick,
        imgWidth, imgMenuRef, imgMenuCheck, imgResize, resizeRevert, imgMenuHide, imgWrap, imgMenu, editTex, texInitValue, insertHtml,
        closeTex, openTex, insertImageDialog
    }
}

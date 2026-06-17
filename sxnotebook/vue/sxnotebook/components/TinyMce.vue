<template>
    <div>
        <textarea :name="name" ref="tiny" :value="modelValue"></textarea>
    </div>
</template>

<style>
    body>.tox-tinymce-aux{
        z-index: 6000 !important;
    }
</style>

<script>
    import tinymce from "tinymce";
    import 'tinymce/themes/silver';
    import 'tinymce/icons/default';
    import 'tinymce/models/dom';
    // import 'tinymce/skins/ui/oxide/skin.min.css';
    // import 'tinymce/skins/ui/oxide/skin.js';
    // import 'tinymce/skins/ui/oxide/skin.shadowdom.js';
    // import 'tinymce/skins/ui/oxide/content.js';

    import 'tinymce/plugins/table';
    import 'tinymce/plugins/code';
    import 'tinymce/plugins/fullscreen';
    import 'tinymce/plugins/image';
    import 'tinymce/plugins/emoticons';
    import 'tinymce/plugins/emoticons/js/emojis.min.js';
    import 'tinymce/plugins/charmap';
    import 'tinymce/plugins/lists';
    import 'tinymce/plugins/link';
    import 'tinymce/plugins/autolink';
    import 'tinymce/plugins/codesample';
    import 'tinymce/plugins/media';
    // import '../tinymce-powerpaste-plugin';
    // import '../tinymce-wordimport-plugin';
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";
    const molEdit = `<svg width="24" height="24" fill="none" stroke-linecap="square" stroke-miterlimit="10" version="1.1" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
 <clipPath>
  <path d="m0 0h244.99v258.25h-244.99z"/>
 </clipPath>
 <path d="m1.4466 0.16338h22.941v24.184h-22.941z" fill="#000" fill-opacity="0" fill-rule="evenodd" stroke-width=".093642"/>
 <path d="m11.923 1.8008 8.6225 4.3112v11.778l-8.6225 4.3112-8.6225-4.3112v-11.778z" fill="#000" fill-opacity="0" fill-rule="evenodd" stroke-width=".093642"/>
 <path d="m11.295 0.54492-8.623 4.3105a1.4048 1.4048 0 0 0-0.77539 1.2559v11.779a1.4048 1.4048 0 0 0 0.77539 1.2559l8.623 4.3105a1.4048 1.4048 0 0 0 1.2559 0l8.623-4.3105a1.4048 1.4048 0 0 0 0.77734-1.2559v-11.779a1.4048 1.4048 0 0 0-0.77734-1.2559l-8.623-4.3105a1.4048 1.4048 0 0 0-1.2559 0zm0.62695 2.8262 7.2188 3.6094v10.041l-7.2168 3.6094-7.2187-3.6094v-10.041z" color="#000000" fill="#222" fill-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="10" style="-inkscape-stroke:none"/>
 <path d="m21.716 18.125-3.4833 3.4833-8.2672-8.2672-0.32514-3.8084 3.8084 0.32517z" fill="#222" fill-rule="evenodd" stroke-width=".093642"/>
 <path d="m9.6719 9.1602a0.37461 0.37461 0 0 0-0.4043 0.4043l0.32422 3.8086a0.37461 0.37461 0 0 0 0.10938 0.23242l8.2676 8.2676a0.37461 0.37461 0 0 0 0.5293 0l3.4824-3.4824a0.37461 0.37461 0 0 0 0-0.53125l-8.2656-8.2656a0.37461 0.37461 0 0 0-0.23438-0.10938zm0.37891 0.7832 3.2305 0.27539 7.9043 7.9062-2.9531 2.9531-7.9043-7.9043z" color="#000000" fill="#fff" fill-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="10" style="-inkscape-stroke:none"/>
 <path d="m23.361 20.42-2.8255 2.8255c-0.08644 0.08644-0.20367 0.135-0.32591 0.135-0.12224 0-0.23948-0.04856-0.32591-0.135l-1.6295-1.6295c-1.6e-5 -1.6e-5 -1.6e-5 -4.3e-5 0-5.8e-5l3.4773-3.4772c1.7e-5 -1.6e-5 4.2e-5 -1.6e-5 5.8e-5 0l1.6295 1.6295c0.18 0.18 0.18 0.47183 0 0.65182z" fill="#222" fill-rule="evenodd" stroke-width=".093642"/>
 <path d="m21.732 17.764a0.37461 0.37461 0 0 0-0.26562 0.11133l-3.4766 3.4766a0.37461 0.37461 0 0 0 0 0.5293l1.6289 1.6289c0.15658 0.15658 0.3684 0.24609 0.58984 0.24609 0.22143 0 0.43522-0.08951 0.5918-0.24609l2.8262-2.8242c0.32314-0.32314 0.32313-0.8585 0-1.1816l-1.6309-1.6289a0.37461 0.37461 0 0 0-0.26367-0.11133zm-2e-3 0.9043 1.3652 1.3652c0.03685 0.03686 0.03685 0.08619 0 0.12305l-2.8242 2.8242c-0.0163 0.0163-0.03945 0.02539-0.0625 0.02539-0.02304 0-0.04426-0.0091-0.06055-0.02539l-1.3652-1.3633z" color="#000000" fill="#fff" fill-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="10" style="-inkscape-stroke:none"/>
</svg>`
;

    export default {
        props: {
            name: String,
            modelValue: String,
            templates: {
                type: Boolean,
                default: true,
            }
        },
        emits: ["update:modelValue", "tex", "ready", "sanitizeContent", "insertImage", "useTemplate", "pasteAs", "drawMol"],
        setup(props, {attrs, emit}){

            // const molEdit = require("@screenx/sxnotebook/assets/img/molEditIcon.svg");
            // console.log(molEdit);

            tinymce.PluginManager.add('pasteAs', (editor, url) => {
                editor.ui.registry.addContextMenu('pasteAs', {
                    update:  (element) => {
                        return [
                            {
                                type: "item",
                                text: "Paste as...",
                                icon: "paste",
                                onAction(){
                                    emit("pasteAs")
                                }
                            }
                        ]
                    }
                });
            });

            const tiny = ref(null);
            const {modelValue, templates} = toRefs(props);
            // const modelValueInit = modelValue.value;
            let editor;
            const w = watch(tiny, async function(val){

                var global = tinymce.util.Tools.resolve('tinymce.PluginManager');
                global.add('insertImage', editor => {
                    editor.ui.registry.addButton('insertImage', {
                        icon: 'image',
                        tooltip: 'Insert image',
                        onAction(){
                            emit("insertImage")
                        }
                    });
                    return {};
                });

                const inst = await tinymce.init({
                    target: val,
                    plugins: [
                        'table', 'code', 'lists', 'fullscreen', 'image', 'emoticons', 'charmap',
                        'link', 'autolink', 'codesample', 'insertImage', 'media', 'pasteAs'// 'powerpaste'
                    ],
                    toolbar: 'undo redo | blocks | fontsizeinput bold italic strikethrough forecolor backcolor alignment | ' +
                        'bullist numlist | link emoticons charmap tex | removeformat fullscreen' + (templates.value ? ' drawMol insertImage template' : ''),
                    base_url: "/static/screenx/tinymce/css",
                    height: "100%",
                    resize: false,
                    removed_menuitems: 'image',
                    contextmenu: "link lists table pasteAs image",
                    // relative_urls : false,
                    // // remove_script_host: false,
                    urlconverter_callback(url){
                        return url;
                    },
                    image_caption: true,
                    promotion: false,
                    entity_encoding: 'raw',
                    image_advtab: true,
                    text_patterns: [
                        // TinyMCE default
                        { start: '*', end: '*', format: 'italic' },
                        { start: '**', end: '**', format: 'bold' },
                        { start: '# ', format: 'h1' },
                        { start: '## ', format: 'h2' },
                        { start: '### ', format: 'h3' },
                        { start: '#### ', format: 'h4' },
                        { start: '##### ', format: 'h5' },
                        { start: '###### ', format: 'h6' },
                        { start: '1. ', cmd: 'InsertOrderedList' },
                        { start: '* ', cmd: 'InsertUnorderedList' },
                        { start: '- ', cmd: 'InsertUnorderedList' },

                        // custom markdown-ish rules
                        { start: '~~', end: '~~', format: 'strikethrough' },
                        { start: '`', end: '`', format: 'code' },
                        { start: "<sup>", end: "</sup>", format: "superscript" },
                        { start: "<sub>", end: "</sub>", format: "subscript" },
                        // TODO: $$ math

                        // commonly used symbols
                        { start: '---', replacement: '—' },
                        { start: '--', replacement: '–' },
                        { start: '+-', replacement: '±' },
                        { start: '~=', replacement: '≃'},
                        { start: '!=', replacement: "≠"},
                        { start: '/=', replacement: "≠"},
                        { start: ":=", replacement: "≔" },
                        { start: "::=", replacement: "⩴" },
                        { start: "=:", replacement: "≕"},
                        { start: "°=", replacement: "≗" },
                        { start: "->", replacement: "→"},
                        { start: "<-", replacement: "←"},
                        { start: "<->", replacement: "↔"},
                        { start: "=>", replacement: "⇒"},
                        { start: "<=", replacement: "⇐"},
                        { start: "<=>", replacement: "⇔"},
                        { start: "...", replacement: "…" },
                        { start: "\\mu", replacement: "μ" },
                        { start: "\\delta", replacement: "δ" },
                        { start: "\\cdot", replacement: "⋅" },

                        // expand _1 or ^1 suffix to superscript/subscript
                        ...[..."0123456789qwertyuiopasdfghjklzxcvbnmQWERTYUIOPLKJHGFDASAZXCVBNM+-=?(){}[]"].flatMap(str => [
                          { start: `^${str}`, replacement: `<sup>${str}</sup>` },
                          { start: `_${str}`, replacement: `<sub>${str}</sub>` },
                        ]),
                        { start: " uL", replacement: " μL" },
                        { start: " uM", replacement: " μM" },
                    ],
                    // video_template_callback: (data) => `<video controls="controls">
                    //     <source src="${data.source}"${data.sourcemime ? ` type="${data.sourcemime}"` : ''} />
                    // </video>`,
                    setup(editor){

                        editor.ui.registry.addIcon("molEdit", molEdit);

                        editor.ui.registry.addButton('tex', {
                            text: 'TeX',
                            tooltip: 'insert TeX formatted math expression',
                            onAction: (_) => {
                                function isTex(node){
                                    return node.tagName == "IMG" && node.classList.contains('TeXFormula');
                                }
                                let tex = null;
                                if(!editor.selection.isCollapsed()){
                                    const snode = editor.selection.getNode();
                                    if(isTex(snode)){
                                        tex = snode;
                                    }
                                    else{
                                        for(const sn of snode.getElementsByTagName("img")){
                                            if(isTex(sn)){
                                                tex = sn;
                                                break;
                                            }
                                        }
                                    }
                                }
                                emit("tex", tex);
                            }
                        });

                        editor.ui.registry.addButton('template', {
                            text: 'Templates',
                            icon: "copy",
                            tooltip: 'Use record template',
                            onAction: (_) => {
                                emit("useTemplate");
                            }
                        });

                        editor.ui.registry.addButton('drawMol', {
                            // text: 'Draw',
                            icon: "molEdit",
                            tooltip: 'Draw molecule or reaction',
                            onAction: (_) => {
                                emit("drawMol");
                            }
                        });

                        let codeEdit = false;
                        editor.on("ExecCommand", function({command}){
                            if(command == "mceCodeEditor"){
                                codeEdit = true;
                            }
                        });

                        editor.on("BeforeSetContent", function(api){
                            if(codeEdit){
                                api.preventDefault();
                                emit("sanitizeContent", api.content);
                            }
                        });

                        editor.on("CloseWindow", function(api){
                            codeEdit = false;
                        });


                        editor.on("Change", debounce(function(){
                            save();
                        }, 300));

                        editor.on("input", debounce(function(){
                            save();
                        }, 300));

                        editor.on("keydown", function(evt){
                            if(evt.keyCode == 9 && !editor.selection.getNode().closest('ul,ol')){
                                evt.preventDefault();
                                runCmd(evt.shiftKey ? 'Outdent' : 'Indent');
                            }
                        });

                        // HACK: setImmediate to register this later than the builtin
                        //       text_patterns expansion
                        setImmediate(() => editor.on("keydown", (e) => {
                            const modifierPressed = e.shiftKey || e.ctrlKey || e.altKey || e.metaKey
                            if (e.key == 'Enter' && !modifierPressed && editor.selection.isCollapsed()) {
                                const node = editor.selection.getNode()
                                if (node.tagName == "P" && node.firstElementChild == null) {
                                    // plain line of text
                                    const text = node.textContent
                                    if (text == '```') {
                                        editor.undoManager.add()
                                        node.textContent = ""
                                        editor.execCommand("CodeSample")
                                        e.preventDefault()
                                    }
                                    else if (text == '---' || text == "***" || text == "~~~" || text == "—") {
                                        editor.undoManager.add()
                                        const hr = document.createElement("hr")
                                        node.textContent = ""
                                        node.parentNode.insertBefore(hr, node)
                                        e.preventDefault()
                                    }
                                }
                            }
                        }, true))

                        editor.ui.registry.addMenuButton('alignment', {
                            // text: 'Alignment',
                            icon: 'align-left',
                            tooltip: "Text alignment",
                            fetch: (callback) =>{
                                const items = [
                                    {
                                        icon: 'align-left', onAction: ()=>editor.execCommand('JustifyLeft'),
                                        text: 'Align left', type: "menuitem",


                                    },
                                    {
                                        icon: 'align-right', onAction: ()=>editor.execCommand('JustifyRight'),
                                        text: 'Align right', type: "menuitem",


                                    },
                                    {
                                        icon: 'align-center', onAction: ()=>editor.execCommand('JustifyCenter'),
                                        text: 'Align center', type: "menuitem",


                                    },
                                    {
                                        icon: 'align-justify', onAction: ()=>editor.execCommand('JustifyFull'),
                                        text: 'Align justify', type: "menuitem",
                                    },
                                    {
                                        icon: 'align-none', onAction: ()=>editor.execCommand('JustifyNone'),
                                        text: 'Align None', type: "menuitem",
                                    },
                                ];
                                callback(items);
                            }
                        });


                        for(const k of Object.keys(attrs)){
                            const val = attrs[k];
                            if(k.match(/on[A-Z].*/) && val && val.constructor === Function){
                                editor.on(k.substring(2).toLowerCase(), val);
                            }
                        }
                    }
                });
                editor = inst[0];
                emit("ready");
                w();
            });

            onBeforeUnmount(function(){
                if(editor){
                    editor.destroy();
                    editor = null;
                }
            })

            function runCmd(cmd, param){
                editor.execCommand(cmd, false, param);
                save();
            }

            function save(){ // 'save' means get content to form field, nothing more
                const val = editor?.getContent();
                if(val != modelValue.value){
                    emit("update:modelValue", val);
                    return val;
                }
            }

            return {
                tiny, runCmd, save // , modelValueInit
            }
        }
    }
</script>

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
    import molEdit from "../assets/img/molEditIcon.svg?raw";
    import {setImmediate} from "node:timers";
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";
//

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
                    license_key: 'gpl',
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
                        }, true));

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

<template>
    <div>
        <textarea :name="name" id="tiny" ref="tiny" v-html="modelValueInit"></textarea>
    </div>
</template>

<style>
    body>.tox{
        z-index: 7000 !important;
    }

/*    .tox-promotion{
        display: none;
    }*/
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
    import 'tinymce/plugins/lists';
    import 'tinymce/plugins/fullscreen';
    import 'tinymce/plugins/image';
    import 'tinymce/plugins/emoticons';
    import 'tinymce/plugins/emoticons/js/emojis.min.js';
    import 'tinymce/plugins/charmap';
    import 'tinymce/plugins/lists';
    import 'tinymce/plugins/link';
    import 'tinymce/plugins/autolink';
    // import '../tinymce-powerpaste-plugin';
    // import '../tinymce-wordimport-plugin';
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";

    export default {
        props: ["name", "modelValue"],
        emits: ["update:modelValue", "tex", "ready", "sanitizeContent", "insertImage"],
        setup(props, {attrs, emit}){
            const tiny = ref(null);
            const {modelValue} = toRefs(props);
            const modelValueInit = modelValue.value;
            let editor;
            const w = watch(tiny, async function(val){

                var global = tinymce.util.Tools.resolve('tinymce.PluginManager');
                global.add('insertImage', editor => {
                    //  editor.ui.registry.addMenuItem('quaa', {
                    //     icon: 'image',
                    //     text: 'Insert image...',
                    //     onAction(){
                    //         console.log("yo");
                    //     }
                    // });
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
                    plugins: ['table', 'code', 'lists', 'fullscreen', 'image', 'emoticons', 'charmap', 'lists', 'link', 'autolink', 'insertImage', // 'powerpaste'
                    ],
                    toolbar: 'undo redo | blocks | fontsizeinput bold italic strikethrough forecolor backcolor alignment | ' +
                        'bullist numlist | link emoticons charmap tex | removeformat fullscreen insertImage',
                    base_url: "/static/sxnotebook/tinymce/css",
                    height: "100%",
                    resize: false,
                    removed_menuitems: 'image',
                    relative_urls : false,
                    remove_script_host: false,
                    image_caption: true,
                    promotion: false,
                    entity_encoding: 'raw',
                    setup(editor){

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


                        editor.on("input", debounce(function(){
                            save();
                        }, 300));

                        editor.on("keydown", function(evt){
                            if(evt.keyCode == 9){
                                evt.preventDefault();
                                runCmd(evt.shiftKey ? 'Outdent' : 'Indent');
                            }
                        });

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
                            // onAction: function(e) {
                            //     tinyMCE.execCommand(this.value());
                            // },
                            // values: [
                            //     // {icon: 'alignleft', value: 'JustifyLeft'},
                            //     // {icon: 'alignright', value: 'JustifyRight'},
                            //     // {icon: 'aligncenter', value: 'JustifyCenter'},
                            //     // {icon: 'alignjustify', value: 'JustifyFull'},
                            // ],
                            // onPostRender: function() {
                            //     // Select the firts item by default
                            //     // this.value('JustifyLeft');
                            // }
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
                const val = editor.save();
                emit("update:modelValue", val);
                return val;
            }

            return {
                tiny, runCmd, save, modelValueInit
            }
        }
    }
</script>
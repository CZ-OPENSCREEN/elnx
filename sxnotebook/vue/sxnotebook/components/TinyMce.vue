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
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";

    export default {
        props: ["name", "modelValue"],
        emits: ["update:modelValue", "tex", "ready"],
        setup(props, {attrs, emit}){
            const tiny = ref(null);
            const {modelValue} = toRefs(props);
            const modelValueInit = modelValue.value;
            let editor;
            const w = watch(tiny, async function(val){
                const inst = await tinymce.init({
                    target: val,
                    plugins: ['table', 'code', 'lists', 'fullscreen', 'image', 'emoticons', 'charmap', 'lists', 'link', 'autolink'],
                    toolbar: 'undo redo | blocks | bold italic forecolor backcolor | ' +
                        'alignleft aligncenter alignright alignjustify | bullist numlist | link emoticons charmap tex | fullscreen',
                    base_url: "/static/sxnotebook/tinymce/css",
                    height: "100%",
                    resize: false,
                    removed_menuitems: 'image',
                    relative_urls : false,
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


                        editor.on("input", debounce(function(){
                            save();
                        }, 300));

                        editor.on("keydown", function(evt){
                            if(evt.keyCode == 9){
                                evt.preventDefault();
                                runCmd(evt.shiftKey ? 'Outdent' : 'Indent');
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
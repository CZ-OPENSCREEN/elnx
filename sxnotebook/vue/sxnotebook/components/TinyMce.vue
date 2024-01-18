<template>
    <div>
        <textarea :name="name" id="tiny" ref="tiny" v-html="modelValueInit"></textarea>
    </div>
</template>

<style>
    body>.tox{
        z-index: 7000 !important;
    }

    .tox-promotion{
        display: none;
    }
</style>

<script>
    import tinymce from "tinymce";
    import 'tinymce/themes/silver';
    import 'tinymce/icons/default';
    import 'tinymce/models/dom';
    // import 'tinymce/skins/ui/oxide/skin.min.css';
    import 'tinymce/skins/ui/oxide/skin.js';
    import 'tinymce/skins/ui/oxide/skin.shadowdom.js';
    import 'tinymce/skins/ui/oxide/content.js';

    import 'tinymce/plugins/table';
    import 'tinymce/plugins/code';
    import 'tinymce/plugins/lists';
    import 'tinymce/plugins/fullscreen';
    import 'tinymce/plugins/image';
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";

    export default {
        props: ["name", "modelValue"],
        emits: ["update:modelValue"],
        setup(props, {attrs, emit}){
            const tiny = ref(null);
            const {modelValue} = toRefs(props);
            const modelValueInit = modelValue.value;
            let editor;
            const w = watch(tiny, async function(val){
                const inst = await tinymce.init({
                    target: val,
                    plugins: ['table', 'code', 'lists', 'fullscreen', 'image'],
                    toolbar: 'undo redo | blocks | bold italic | ' +
                        'alignleft aligncenter alignright alignjustify | indent outdent | ' +
                        'table tableinsertdialog tablecellprops tableprops advtablerownumbering | fullscreen',
                    base_url: "/static/sxnotebook/tinymce/css",
                    height: "100%",
                    resize: false,
                    setup(editor){
                        editor.on("input", debounce(function(){
                            emit("update:modelValue", editor.save());
                            console.log("save");
                        }, 300));

                        for(const k of Object.keys(attrs)){
                            const val = attrs[k];
                            if(k.match(/on[A-Z].*/) && val && val.constructor === Function){
                                editor.on(k.substring(2).toLowerCase(), val);
                            }
                        }
                        // editor.on("drop", function(evt){
                        //     evt.preventDefault();
                        // });
                    }
                });
                editor = inst[0]
                w();
            });

            onBeforeUnmount(function(){
                if(editor){
                    editor.destroy();
                    editor = null;
                }
            })

            function runCmd(cmd, param){
                console.log(cmd, param);
                editor.execCommand(cmd, false, param);
            }

            function save(){
                return editor.save();
            }

            return {
                tiny, runCmd, save, modelValueInit
            }
        }
    }
</script>
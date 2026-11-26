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
    import {ref, watch, onBeforeUnmount, toRefs} from "vue";
    import {debounce} from "quasar";
    import tinymce from "tinymce";
    import 'tinymce/themes/silver';
    import 'tinymce/icons/default';
    import 'tinymce/models/dom';
    import 'tinymce/skins/ui/oxide/skin.js';
    import 'tinymce/skins/ui/oxide/skin.shadowdom.js';
    import 'tinymce/skins/ui/oxide/content.js';
    import 'tinymce/skins/content/default/content.js';

    import 'tinymce/plugins/lists';
    import 'tinymce/plugins/emoticons';
    import 'tinymce/plugins/emoticons/js/emojis.min.js';
    import 'tinymce/plugins/charmap';
    import 'tinymce/plugins/link';
    import 'tinymce/plugins/autolink';

    export default {
        props: ["modelValue", "name"],
        emits: ["update:modelValue"],
        setup(props, {emit, attrs}){
            const tiny = ref(null);
            let editor;
            const {modelValue} = toRefs(props);
            const w = watch(tiny, async function(val){
                if(val){
                    const inst = await tinymce.init({
                        license_key: 'gpl',
                        target: val,
                        plugins: ["lists", "emoticons", "charmap", "link", "autolink"],
                        promotion: false,
                        entity_encoding: 'raw',
                        paste_data_images: false,
                        urlconverter_callback(url){
                            return url;
                        },
                        setup(editor){
                            // let codeEdit = false;
                            // editor.on("ExecCommand", function({command}){
                            //     if(command == "mceCodeEditor"){
                            //         codeEdit = true;
                            //     }
                            // });

                            // editor.on("CloseWindow", function(api){
                            //     codeEdit = false;
                            // });

                            editor.on("Change", debounce(function(){
                                save();
                            }, 300));

                            editor.on("input", debounce(function(){
                                save();
                            }, 300));
                        }
                    });
                    editor = inst[0];

                    for(const k of Object.keys(attrs)){
                        const val = attrs[k];
                        if(k.match(/on[A-Z].*/) && val && val.constructor === Function){
                            editor.on(k.substring(2).toLowerCase(), val);
                        }
                    }
                    w();
                }
            });

            onBeforeUnmount(function(){
                if(editor){
                    editor.destroy();
                    editor = null;
                }
            })

            function save(){ // 'save' means get content to form field, nothing more
                if(editor){
                    const val = editor.getContent();
                    if(val != modelValue.value){
                        emit("update:modelValue", val);
                        return val;
                    }
                }
            }

            function runCmd(cmd, param){
                editor.execCommand(cmd, false, param);
                save();
            }

            return {tiny, save, runCmd}
        }
    }
</script>

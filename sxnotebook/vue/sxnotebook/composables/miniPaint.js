import {ref, watch, nextTick} from "vue";
import {Cookies} from "quasar";

import {Buffer} from 'buffer';
import axios from "axios";
import {urls} from "@screenx/core/utils";


export default function(recFiles, miniPaintRef, insertImage, saveConcept){

    const draw = ref(false);
    let _editor = null;
    watch(draw, function(val){
        if(!val){
            _editor = null;
        }
    });

    function getEditor(){
        return new Promise((resolve, reject)=>{
            if(_editor){
                resolve(_editor);
            }
            let c = 0;
            const i = setInterval(function(){
                if(miniPaintRef.value){
                    const w = miniPaintRef.value.contentWindow;
                    if(w.FileOpen){
                        _editor = w;
                        clearInterval(i);
                        setTimeout(function(){
                            resolve(_editor);
                        }, 200);
                        
                    }
                }
                c++
                if(c >= 20){
                    reject();
                }
            }, 200);
        });
    }

    async function editImage(rf){
        draw.value = true;

        if(rf.json_data){
            const json = (await axios.get(rf.json_data)).data;
            const editor = await getEditor();
            editor.FileOpen.load_json(json);
        }
        else{
            const imgData = (await axios.get(
                rf.url,
                {
                    responseType: 'arraybuffer'
                }
            )).data

            const imgHref = `data:image/png;base64, ${new Buffer(imgData, 'binary').toString('base64')}`;
            const editor = await getEditor();
            editor.FileOpen.file_open_data_url_handler(imgHref)
        }


        // const w = watch(miniPaintRef, function(val){
        //     w();
        //     if(val){
        //         const mpi = setInterval(async function(){
        //             if(val.contentWindow.FileOpen){
        //                 clearInterval(mpi);
                        

        //                 val.contentWindow.FileOpen.file_open_data_url_handler(imgHref);
        //             }
        //         }, 200)
        //     }
        // });
    }

    //if IE 11 or Edge
    function isMs() {
        //ie11
        if( !(window.ActiveXObject) && "ActiveXObject" in window )
            return true;
        //edge
        if( navigator.userAgent.indexOf('Edge/') != -1 )
            return true;
        return false;
    }

    function getImage(){
        return new Promise(async function(resolve, reject){
            const editor = await getEditor();
            const Layers = editor.Layers;
            const tempCanvas = document.createElement("canvas");
            const tempCtx = tempCanvas.getContext("2d");
            const dim = Layers.get_dimensions();
            tempCanvas.width = dim.width;
            tempCanvas.height = dim.height;
            Layers.convert_layers_to_canvas(tempCtx);
            
            if(isMs() == false){
                //update image using blob (faster)
                tempCanvas.toBlob(function(blob){
                    // alert('Data length: ' + blob.size);
                    resolve(blob);
                }, 'image/png');
            }
            else{
                //slow way for IE, Edge
                const data = tempCanvas.toDataURL();
                // alert('Data length: ' + data.length);
                resolve(data);
            }
        });
    }

    async function saveImage(insert=false){
        const fd = new FormData();
        const editor = await getEditor();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("image", await getImage());
        fd.set("json", editor.FileSave.export_as_json());

        // if(f){
        //     fd.set("name", `annotation_${f.id}.svg`);
        // }
        const res = (await axios.post(await urls("notebook:upload-file"), fd)).data;
        recFiles.value.push(...res.files);
        draw.value = false;
        if(insert){
            insertImage(res.files[0]);
        }
        await nextTick();
        saveConcept();
    }

    return {
        editImage, saveImage, draw
    }
}
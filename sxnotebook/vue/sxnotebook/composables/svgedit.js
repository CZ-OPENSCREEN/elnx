import {ref, watch, nextTick} from "vue";
import {Cookies} from "quasar";
import axios from "axios";
import {urls} from "@screenx/core/utils.js";
import {Buffer} from 'buffer';

export default function(recFiles, svgEditor, insertImage, saveConcept){
    function svgTemplate(width, height, url){
        return `<svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg" xmlns:svg="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
         <g class="layer">
          <title>Layer 1</title>
          <image height="${height}" id="svg_1" width="${width}" x="0" xlink:href="${url}" y="0"/>
         </g>
        </svg>`
    }

    const draw = ref(false);
    let _svgEditor = null;
    watch(draw, function(val){
        if(!val){
            _svgEditor = null;
        }
    });

    function getSvgEditor(){
        return new Promise((resolve, reject)=>{
            if(_svgEditor){
                resolve(_svgEditor);
            }
            let c = 0;
            const i = setInterval(function(){
                if(svgEditor.value){
                    const w = svgEditor.value.contentWindow;
                    if(w.svgEditor && w.svgEditor.isReady){
                        _svgEditor = w.svgEditor;
                        clearInterval(i);
                        setTimeout(function(){
                            resolve(_svgEditor);
                        }, 200);
                        
                    }
                }
                c++
                if(c >= 20){
                    clearInterval(i)
                    reject("SVG edit did not initialize in time");
                }
            }, 200);
        });
    }
    
    async function saveDrawing(insert=false){
        const fd = new FormData();
        const svgEdit = await getSvgEditor();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("drawing", svgEdit.svgCanvas.getSvgString())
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

    async function annotateImage(img, thumbnail){
        let svg;
        if(img.type.split("/")[1] == "svg+xml"){
            svg = (await axios.get(img.url)).data;
        }
        else{

            const res = (
                await axios.get(
                    await urls("notebook:image-info", [img.id, thumbnail ? 'large' : 'full'])
                    // thumbnail ? img.thumbnails.large : img.url,
                )
            ).data;
            const imgData = (await axios.get(
                thumbnail ? img.thumbnails.large : img.url,
                {
                    responseType: 'arraybuffer'
                }
            )).data

            const imgHref = `data:image/png;base64, ${new Buffer(imgData, 'binary').toString('base64')}`;
            svg = svgTemplate(
                res.width, res.height,
                imgHref,
            )
        }
        draw.value = true;
        const svgEditor = await getSvgEditor();
        svgEditor.loadFromString(svg);
    }

    return {
        annotateImage, draw, saveDrawing
    }
}

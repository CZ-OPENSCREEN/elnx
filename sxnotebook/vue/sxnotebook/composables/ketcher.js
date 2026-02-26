import {watch, ref} from "vue";
import {Notify} from "quasar";

export default function(ketcherRef, upload, insert){

    let ketcher;
    function ketcherLoader(iframe){
        return new Promise(function(resolve){
            const interval = setInterval(function(){
                if(iframe.value && iframe.value.contentWindow.ketcher){
                    resolve(iframe.value.contentWindow.ketcher);
                    clearInterval(interval);
                }
            }, 200);
        });
    }

    const loading = ref(false);

    watch(ketcherRef, async function(val){
        if(val){
            loading.value = true;
            ketcher = await ketcherLoader(ketcherRef);
            loading.value = false;
        }
        else{
            ketcher = null;
        }
    });

    async function insertMol(){
        const ketFmt = await ketcher.getKet();
        const svg = await ketcher.generateImage(ketFmt, {outputFormat: "svg"});
        const res = await upload(
            new File([svg], "molecule.svg", {type: svg.type}),
            ketFmt,
        )
        insert(res.files[0]);
    }

    async function _loadMol(mol){
        let i = 0;
        return new Promise(function(resolve, reject){
            const interval = setInterval(function(){
                if(ketcher){
                    ketcher.setMolecule(JSON.stringify(mol));
                    clearInterval(interval);
                    resolve();
                }
                i++;
                if(i > 10){
                    clearInterval(interval);
                    reject("Ketcher did not intialize in time");
                }
            }, 200)
        });
    }

    async function loadMol(mol){
        try{
            await _loadMol(mol);
        }
        catch(e){
            Notify.create({
                type: "negative",
                message: "Ketcher initiation failed",
            })
        }
    }

    return {
        insertMol, loading, loadMol
    }
}

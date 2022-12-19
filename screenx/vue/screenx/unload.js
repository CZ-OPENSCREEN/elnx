export default function(){
    let fd;
    let htmlForm;
    let additions;
    let submitted = false;

    function unloadCallback(e){
        if(submitted){
            submitted = false;
            return;
        }
        const nfd = new FormData(htmlForm.value);
        for(const key of Object.keys(additions)){
            const value = additions[key];
            nfd.set(key, JSON.stringify(value));
        }

        const fdk = [...fd.keys()];
        const nfdk = [...nfd.keys()];

        let block = false;
        if(fdk.length == nfdk.length){
            for(let i=0; i<fdk.length; i++){
                const fi = fdk[i], nfi = nfdk[i];
                if(fi != nfi){
                    block = true;
                    break;
                }
                if(fi == "attachments"){
                    continue;
                }
                if(fd.get(fi) != nfd.get(nfi)){
                    block = true;
                    break;
                }
            }
        }
        else{
            block = true;
        }

        if(block){
            e.preventDefault();
            e.returnValue = "";
        }
    }

    function register(form, ads=null){
        htmlForm = form;
        function update(){
            additions = ads || {};
            fd = new FormData(htmlForm.value);
            for(const key of Object.keys(additions)){
                const value = additions[key];
                fd.set(key, JSON.stringify(value));
            }
        }
        update();
        window.addEventListener("beforeunload", unloadCallback);
        return update;
    };

    function unregister(){
        window.removeEventListener("beforeunload", unloadCallback);
    };

    return {register, unregister}
}

export function unloadCheck2(isChanged){

    function unloadCallback(e){
        if(isChanged.value){
            e.preventDefault();
            e.returnValue = "";
        }
    }

    function register() {
        window.addEventListener("beforeunload", unloadCallback);
    }

    function unregister(){
        window.removeEventListener("beforeunload", unloadCallback);
    }

    return {register, unregister}
}

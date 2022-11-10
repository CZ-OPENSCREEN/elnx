export function unloadCheck(){
    let fd;
    let htmlForm;
    let additions;

    function unloadCallback(e){
        const nfd = new FormData(htmlForm.value);
        for (let [key, value] of Object.entries(additions)) {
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

    const register = (form, ads={}) =>
    {
        htmlForm = form;
        additions = ads;
        fd = new FormData(htmlForm.value);
        for (let [key, value] of Object.entries(additions)) {
            fd.set(key, JSON.stringify(value));
        }
        window.addEventListener("beforeunload", unloadCallback);
    };

    const unregister = function(){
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

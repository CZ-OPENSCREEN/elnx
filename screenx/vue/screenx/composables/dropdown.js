export function hoverDropdown(modelValue=null, callback=null, timeout=500){
    let to;

    function onMouseenter(){
        if(modelValue){
            modelValue.value = true;
        }
        if(callback){
            callback(true);
        }
        if(to){
            clearTimeout(to);
            to = null;
        }
    }

    function onMouseleave(){
        to = setTimeout(()=>{
            if(modelValue){
                modelValue.value = false;
            }
            if(callback){
                callback(false);
            }
        }, timeout)
    }

    return {
        onMouseenter,
        onMouseleave,
    }
}
import {ref, provide} from "vue";


export default function(){
    const fabs = ref([]);
    const fabComponents = {};
    function addFab(key, props, component=null){
        for(const f of fabs.value){
            if(key == f.key){
                return;
            }
        }
        if(component){
            fabComponents[key] = component;
        }
        fabs.value.push({key, props});
    }

    return {fabs, fabComponents, addFab}
}
import {defineAsyncComponent} from "vue";



export default class BrowseBase{

    /*
    components = {
        appNamespace: {
            row: '/path/to/rowComponent',
            detail: '/path/to/detailComponent',
            edit: ...,
            export: ...,
            actions: ...,
            filterSearch: function(value, filterList, origFilterFunction){}
        }
    }
    */

    rowDefault = import("/src/screenx/components/browse/DefaultRow");
    detailDefault = import("/src/screenx/components/browse/DetailComponent");
    editDefault = import("/src/screenx/components/forms/EditObject");
    exportDefault = import("/src/screenx/components/BrowseExport");
    actionsDefault = import("/src/screenx/components/browse/ObjectActions");

    components = {}

    filterSearch(){
        return null;
    }

    getComponent(name){
        const ns = this.cfg.appNamespace;
        let cps = this.components[ns];
        let cp;
        if(cps && cps[name]){
            cp = cps[name];
            // cps = this.defaultComponents;
        }
        else{
            cp = this[`${name}Default`];
        }
        
        return defineAsyncComponent({
            loader: ()=>cp
        })
        // if(cp.constructor === String){
        //     // return import(cp);
        // }
        // else{
        //     return cp;
        // }
    }

    constructor(cfg){
        this.cfg = cfg;
    }
}
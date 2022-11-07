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
    filterSearchDefault = null;

    components = {}

    getComponent(name){
        const ns = this.cfg.appNamespace;
        let cps = this.components[ns];
        let cp;
        if(cps){
            cp = cps[name];
            // cps = this.defaultComponents;
        }
        else{
            cp = this[`${name}Default`];
        }
        
        if(cp.constructor === String){
            // return import(cp);
            return defineAsyncComponent({
                loader: ()=>{cp}
            })
        }
        else{
            return cp;
        }
    }

    constructor(cfg){
        this.cfg = cfg;
    }
}
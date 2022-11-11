import {defineAsyncComponent} from "vue";



export default class BrowseBase{

    /*
    components = {
        appNamespace: {
            row: import('/path/to/rowComponent'),
            detail: import('/path/to/detailComponent'),
            edit: ...,
            export: ...,
            actions: ...,
            objectAcrtions: ...,
        }
    }

    tableFields = {
        tableCol: import('/path/to/table/field/component'),
        ...
    }
    */


    rowDefault = import("/src/screenx/components/browse/DefaultRow");
    detailDefault = import("/src/screenx/components/browse/DetailComponent");
    editDefault = import("/src/screenx/components/forms/EditObject");
    exportDefault = import("/src/screenx/components/BrowseExport");
    actionsDefault = null;
    objectActionsDefault = import("/src/screenx/components/browse/ObjectActions");

    components = {}
    tableFields = {}

    filterSearch(){
        /*
            return async function(value, filterList, origFilterFn){
                axios.get(this.cfg ...)
                ...
                return res;
            }
        */
        return null;
    }

    getTableCol(name){
        return defineAsyncComponent({
            loader: ()=>this.tableFields[name],
        })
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
        if(cp){
            return defineAsyncComponent({
                loader: ()=>cp
            })
        }
        else{
            return null;
        }
    }

    constructor(cfg){
        this.cfg = cfg;
    }
}
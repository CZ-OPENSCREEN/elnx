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
            objectActions: ...,
        }
    }

    tableFields = {
        tableCol: import('/path/to/table/field/component'),
        ...
    }
    */

    customFilterProps = {}
    customFilterButtonColor = ""
    rowDefault = import("@screenx/core/components/browse/DefaultRow");
    detailDefault = import("@screenx/core/components/browse/DetailComponent");
    editDefault = import("@screenx/core/components/forms/EditObject");
    exportDefault = import("@screenx/core/components/BrowseExport");
    actionsDefault = null;
    topLefttDefault = null;
    topRightDefault = null;
    afterFiltersDefault = null;
    objectActionsDefault = import("@screenx/core/components/browse/ObjectActions");
    statisticsDefault = import("@screenx/core/components/browse/StatisticComponent")
    underFiltersDefault = null;
    appendFiltersDefault = null;

    editDialogAttrs = {}
    components = {}
    templateComponents = {}
    tableFields = {}
    static editFields = {}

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

    getTableColStyle(ns, name){
        return "";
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

    getTemplateComponents(){
        const res = {};
        for(const key of Object.keys(this.templateComponents)){
            const val = this.templateComponents[key];
            res[key] = defineAsyncComponent({
                loader: ()=>val
            })
        }
        return res;
    }

    constructor(cfg){
        this.cfg = cfg;
    }
}
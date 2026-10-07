import BrowseBase from "../browseCfgBase.js";

import { processGlobImport } from "../utils.js";

const browseComponents = processGlobImport(/\/packages\/(\w+)\/config\/browse\.js/, import.meta.glob("/packages/*/config/browse.js"));

const style = "max-width: 250px; white-space: pre-wrap; word-break: break-word;"

export default class Browse extends BrowseBase{

    static filters = {
        bool: ()=>import("../components/browse/filters/FilterBool.vue"),
        date: ()=>import("../components/browse/filters/FilterDate.vue"),
        id: ()=>import("../components/browse/filters/FilterId.vue"),
        num: ()=>import("../components/browse/filters/FilterNum.vue"),
        numplus: ()=>import("../components/browse/filters/FilterNumPlus.vue"),
        select: ()=>import("../components/browse/filters/FilterSelect.vue"),
        ontologyselect: ()=>import("../components/browse/filters/FilterOntologySelect.vue"),
        str: ()=>import("../components/browse/filters/FilterStr.vue"),
        // structure: ()=>import("@screenx/sxcm/browse/filters/FilterStructure.vue"),
        tags: ()=>import("../components/browse/filters/FilterTags.vue"),
        prop: ()=>import("../components/browse/filters/FilterProp.vue"),
    }

    tableFields = {
        LinkField: ()=>import("../browse/fields/LinkField.vue"),
        ObjectField: ()=>import("../browse/fields/ObjectField.vue"),
        TagField: ()=>import("../browse/fields/TagField.vue"),
        FundField: ()=>import("../browse/fields/FundField.vue"),
        DescriptionField: ()=>import("../browse/fields/DescriptionField.vue"),
        BooleanField: ()=>import("../browse/fields/BooleanField.vue"),
        UserField: ()=>import("../browse/fields/UserField.vue"),
        ProjectNameField: ()=>import("../browse/fields/ProjectNameField.vue"),
        NameField: ()=>import("../browse/fields/NameField.vue"),
    }

    components = {
        projects: {
            row: ()=>import("../browse/rows/Projects.vue"),
            detail: ()=>import("../browse/detail/Project.vue"),
            edit: ()=>import("../edit_project/EditProject.vue"),
            objectActions: ()=>import("../browse/rows/ProjectActions.vue"),
        },
    }

    field2style = {
        name: style,
        project: style,
        description: style,
        label: style,
    };

    getTableColStyle(ns, name){
        return this.field2style[name] || "";
    }
}


export async function getClass(cfg){
    try{
        return (await browseComponents[cfg.cfg?.module || cfg.module]()).default;
    }
    catch(e){
        return Browse;
    }
}


export async function getInstance(cfg){
    const Cls = await getClass(cfg)
    return new Cls(cfg);
}

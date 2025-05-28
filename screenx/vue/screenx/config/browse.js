import BrowseBase from "@screenx/core/browseCfgBase";


const style = "max-width: 250px; white-space: pre-wrap; word-break: break-word;"

export default class Browse extends BrowseBase{

    static filters = {
        bool: import("@screenx/core/components/browse/filters/FilterBool"),
        date: import("@screenx/core/components/browse/filters/FilterDate"),
        id: import("@screenx/core/components/browse/filters/FilterId"),
        num: import("@screenx/core/components/browse/filters/FilterNum"),
        numplus: import("@screenx/core/components/browse/filters/FilterNumPlus"),
        select: import("@screenx/core/components/browse/filters/FilterSelect"),
        ontologyselect: import("@screenx/core/components/browse/filters/FilterOntologySelect"),
        str: import("@screenx/core/components/browse/filters/FilterStr"),
        // structure: import("@screenx/sxcm/browse/filters/FilterStructure"),
        tags: import("@screenx/core/components/browse/filters/FilterTags"),
    }

    tableFields = {
        LinkField: import("@screenx/core/browse/fields/LinkField"),
        // ProjectLinkField: import("@screenx/core/browse/fields/ProjectLinkField"),
        ObjectField: import("@screenx/core/browse/fields/ObjectField"),
        TagField: import("@screenx/core/browse/fields/TagField"),
        FundField: import("@screenx/core/browse/fields/FundField"),
        DescriptionField: import("@screenx/core/browse/fields/DescriptionField"),
        BooleanField: import("@screenx/core/browse/fields/BooleanField"),
        UserField: import("@screenx/core/browse/fields/UserField"),
        // NotebookField: import("@screenx/core/browse/fields/NotebookField"),
        // NotebookDatesField: import("@screenx/core/browse/fields/NotebookDatesField"),
        ProjectNameField: import("@screenx/core/browse/fields/ProjectNameField"),
        NameField: import("@screenx/core/browse/fields/NameField"),
    }

    components = {
        projects: {
            row: import("@screenx/core/browse/rows/Projects"),
            detail: import("@screenx/core/browse/detail/Project"),
            edit: import("@screenx/core/edit_project/EditProject"),
            objectActions: import("@screenx/core/browse/rows/ProjectActions"),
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


export function getClass(cfg){
    try{
        const b = require(`@screenx/${cfg.module}/config/browse`).default;
        return b;
    }
    catch(e){
        return Browse;
    }
}


export function getInstance(cfg){
    const Cls = getClass(cfg)
    return new Cls(cfg);
}
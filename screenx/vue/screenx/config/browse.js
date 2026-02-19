import BrowseBase from "../browseCfgBase.js";


const style = "max-width: 250px; white-space: pre-wrap; word-break: break-word;"

export default class Browse extends BrowseBase{

    static filters = {
        bool: import("../components/browse/filters/FilterBool.vue"),
        date: import("../components/browse/filters/FilterDate.vue"),
        id: import("../components/browse/filters/FilterId.vue"),
        num: import("../components/browse/filters/FilterNum.vue"),
        numplus: import("../components/browse/filters/FilterNumPlus.vue"),
        select: import("../components/browse/filters/FilterSelect.vue"),
        ontologyselect: import("../components/browse/filters/FilterOntologySelect.vue"),
        str: import("../components/browse/filters/FilterStr.vue"),
        // structure: import("@screenx/sxcm/browse/filters/FilterStructure.vue"),
        tags: import("../components/browse/filters/FilterTags.vue"),
        prop: import("../components/browse/filters/FilterProp.vue"),
    }

    tableFields = {
        LinkField: import("@screenx/core/browse/fields/LinkField.vue"),
        // ProjectLinkField: import("@screenx/core/browse/fields/ProjectLinkField.vue"),
        ObjectField: import("@screenx/core/browse/fields/ObjectField.vue"),
        TagField: import("@screenx/core/browse/fields/TagField.vue"),
        FundField: import("@screenx/core/browse/fields/FundField.vue"),
        DescriptionField: import("@screenx/core/browse/fields/DescriptionField.vue"),
        BooleanField: import("@screenx/core/browse/fields/BooleanField.vue"),
        UserField: import("@screenx/core/browse/fields/UserField.vue"),
        // NotebookField: import("@screenx/core/browse/fields/NotebookField.vue"),
        // NotebookDatesField: import("@screenx/core/browse/fields/NotebookDatesField.vue"),
        ProjectNameField: import("@screenx/core/browse/fields/ProjectNameField.vue"),
        NameField: import("@screenx/core/browse/fields/NameField.vue"),
    }

    components = {
        projects: {
            row: import("@screenx/core/browse/rows/Projects.vue"),
            detail: import("@screenx/core/browse/detail/Project.vue"),
            edit: import("@screenx/core/edit_project/EditProject.vue"),
            objectActions: import("@screenx/core/browse/rows/ProjectActions.vue"),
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
        const b = require(`@screenx/${cfg.module}/config/browse.js`).default;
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
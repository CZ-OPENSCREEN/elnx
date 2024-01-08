import BrowseBase from "@screenx/core/browseCfgBase";


export default class Browse extends BrowseBase{

    // editFields = {
    //     StructureInput: import("@screenx/core/components/forms/StructureInput")
    // }

    static filters = {
        bool: import("@screenx/core/components/browse/filters/FilterBool"),
        date: import("@screenx/core/components/browse/filters/FilterDate"),
        id: import("@screenx/core/components/browse/filters/FilterId"),
        num: import("@screenx/core/components/browse/filters/FilterNum"),
        select: import("@screenx/core/components/browse/filters/FilterSelect"),
        str: import("@screenx/core/components/browse/filters/FilterStr"),
        // structure: import("@screenx/sxcm/browse/filters/FilterStructure"),
        tags: import("@screenx/core/components/browse/filters/FilterTags"),
    }

    tableFields = {
        LinkField: import("@screenx/core/components/browse/LinkField"),
        // ProjectLinkField: import("@screenx/core/components/browse/ProjectLinkField"),
        ObjectField: import("@screenx/core/components/browse/ObjectField"),
        TagField: import("@screenx/core/components/browse/TagField"),
        // ExperimentStatusField: import("@screenx/core/components/browse/ExperimentStatusField"),
        FundField: import("@screenx/core/components/browse/FundField"),
        DescriptionField: import("@screenx/core/components/browse/DescriptionField"),
        BooleanField: import("@screenx/core/components/browse/BooleanField"),
        UserField: import("@screenx/core/components/browse/UserField"),
        NotebookField: import("@screenx/core/components/browse/NotebookField"),
        NotebookDatesField: import("@screenx/core/components/browse/NotebookDatesField"),
        ProjectNameField: import("@screenx/core/components/browse/ProjectNameField"),
    }

    components = {
        // plates: {
        //     row: import("@screenx/sxcm/browse/rows/Plates"),
        //     detail: import("@screenx/sxcm/browse/detail/Plate"),
        //     actions: import("@screenx/sxcm/browse/PlatesActions"),
        //     edit: import("@screenx/sxcm/create_plate/App"),
        //     objectActions: import("@screenx/sxcm/browse/rows/PlatesActions"),
        // },
        // "plates:reformats": {
        //     detail: import("@screenx/sxcm/browse/detail/Reformats"),
        // },
        // samples: {
        //     row: import("@screenx/sxcm/browse/rows/Samples"),
        //     detail: import("@screenx/sxcm/browse/detail/Sample"),
        //     objectActions: import("@screenx/sxcm/browse/rows/SamplesActions"),
        // },
        // samplesolid: {
        //     row: import("@screenx/sxcm/browse/rows/SampleSolid"),
        //     detail: import("@screenx/sxcm/browse/detail/SampleSolid"),
        //     objectActions: import("@screenx/sxcm/browse/rows/SampleSolidActions"),
        // },
        // structures: {
        //     row: import("@screenx/sxcm/browse/rows/Compounds"),
        //     detail: import("@screenx/sxcm/browse/detail/Structure"),
        //     edit: import("@screenx/sxcm/components/StructureEditForm"),
        // },
        projects: {
            row: import("@screenx/core/browse/rows/Projects"),
            detail: import("@screenx/core/browse/detail/Project"),
            edit: import("@screenx/core/edit_project/EditProject"),
            objectActions: import("@screenx/core/browse/rows/ProjectActions"),
        },
        // experiments: {
        //     row: import("@screenx/sxassay/browse/rows/Experiments"),
        //     detail: import("@screenx/sxassay/browse/detail/Experiment"),
        //     export: import("@screenx/sxassay/export/ExperimentBrowseExport"),
        //     objectActions: import("@screenx/sxassay/browse/rows/ExperimentsActions"),
        //     edit: import("@screenx/sxassay/edit_experiment/App"),
        // },
        // platesamples: {
        //     detail: import("@screenx/sxcm/browse/detail/PlateSample"),
        // },
        // assayplates: {
        //     edit: import("@screenx/sxassay/create_ap/App"),
        // }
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
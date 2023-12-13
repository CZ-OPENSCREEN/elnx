import BrowseBase from "@screenx/core/browseCfgBase";




export default class Browse extends BrowseBase{
    editDefault = import("./EditObject");
    tableFields = {
        LinkField: import("@screenx/core/components/browse/LinkField"),
        // ProjectLinkField: import("@screenx/core/components/browse/ProjectLinkField"),
        ObjectField: import("@screenx/core/components/browse/ObjectField"),
        ExperimentStatusField: import("@screenx/core/components/browse/ExperimentStatusField"),
        FundField: import("@screenx/core/components/browse/FundField"),
        TagField: import("@screenx/core/components/browse/TagField"),
        DescriptionField: import("@screenx/core/components/browse/DescriptionField"),
        // SampleField: import("@screenx/core/components/browse/SampleField"),
        // PlateField: import("@screenx/core/components/browse/PlateField"),
        // MWField: import("@screenx/core/components/browse/MWField"),
        // StructureNameField: import("@screenx/core/components/StructureNameField"),
        // NumberSampleField: import("@screenx/core/components/browse/NumberSampleField"),
        BooleanField: import("@screenx/core/components/browse/BooleanField"),
        UserField: import("@screenx/core/components/browse/UserField"),
        NotebookField: import("@screenx/core/components/browse/NotebookField"),
        NotebookDatesField: import("@screenx/core/components/browse/NotebookDatesField"),
        ProjectNameField: import("@screenx/core/components/browse/ProjectNameField"),
    }

    components = {
        projects: {
            row: import("@screenx/core/browse/rows/Projects"),
            detail: import("@screenx/core/browse/detail/Project"),
            edit: import("@screenx/core/edit_project/EditProjectForm"),
            objectActions: import("@screenx/core/browse/rows/ProjectActions"),
        },
    }
}

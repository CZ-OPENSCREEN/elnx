import Browse from "@screenx/core/config/browse";

export default class NotebookBrowse extends Browse{

    constructor(cfg){
        super(cfg);
        // this.components.projects.actions = import("../browse/NotebookActions");
        this.components.notebooks = {
            ...this.components.projects,
            // actions: import("../browse/NotebookActions")
            topLeft: import("../browse/TemplateBrowseButton"),
            objectActions: import("../browse/NotebookObjectActions.vue"),
        }
        this.tableFields.NotebookDatesField = import("../browse/fields/NotebookDatesField")
    }

    // components = {
    //     projects: {
    //         // ...Browse.components.projects,
    //         actions: import("../browse/NotebookActions"),
    //     },

    // }
}

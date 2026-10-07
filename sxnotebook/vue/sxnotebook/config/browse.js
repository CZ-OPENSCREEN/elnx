import Browse from "@screenx/core/config/browse.js";

export default class NotebookBrowse extends Browse{

    constructor(cfg){
        super(cfg);
        // this.components.projects.actions = import("../browse/NotebookActions");
        this.components.notebooks = {
            ...this.components.projects,
            // actions: import("../browse/NotebookActions")
            topLeft: ()=>import("../browse/TemplateBrowseButton.vue"),
            objectActions: ()=>import("../browse/NotebookObjectActions.vue"),
            topRight: ()=>import("../browse/NotebookFullTextSearch.vue"),
        }
        this.tableFields.NotebookDatesField = ()=>import("../browse/fields/NotebookDatesField.vue")
    }

    // components = {
    //     projects: {
    //         // ...Browse.components.projects,
    //         actions: import("../browse/NotebookActions"),
    //     },

    // }
}

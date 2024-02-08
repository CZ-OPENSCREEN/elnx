import Browse from "@screenx/core/config/browse";

export default class NotebookBrowse extends Browse{

    constructor(cfg){
        super(cfg);
        this.components.projects.actions = import("../browse/NotebookActions");
        console.log(this.components);
    }

    // components = {
    //     projects: {
    //         // ...Browse.components.projects,
    //         actions: import("../browse/NotebookActions"),
    //     },

    // }
}

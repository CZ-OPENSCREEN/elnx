import Browse from "@screenx/core/config/browse";

export default class MetadataBrowse extends Browse{

    constructor(cfg){
        super(cfg);
    }

     components = {
         templates: {
             // ...Browse.components.projects,
             edit: import("../editTemplate/App"),
         },
     }
}

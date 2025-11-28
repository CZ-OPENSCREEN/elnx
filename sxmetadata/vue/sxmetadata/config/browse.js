import Browse from "@screenx/core/config/browse";

export default class MetadataBrowse extends Browse{

     components = {
         templates: {
             // ...Browse.components.projects,
             edit: import("../editTemplate/EditTemplate"),
         },
     }
}

import Browse from "@screenx/core/config/browse.js";

export default class MetadataBrowse extends Browse{

     components = {
         templates: {
             // ...Browse.components.projects,
            detail: ()=>import("../browse/detail/MetadataTemplate.vue"),
            edit: ()=>import("../editTemplate/EditTemplate.vue"),
         },
     }
}

import Browse from "@screenx/core/config/browse";

const b = new Browse()

export default class ElnxBrowse extends Browse{

    components = {
        devices: {
            edit: ()=>import("../DeviceEdit.vue"),
        },
        projects: b.components.projects,

    }
}

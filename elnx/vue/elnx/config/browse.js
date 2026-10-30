import Browse from "@screenx/core/config/browse";

export default class ElnxBrowse extends Browse{

    constructor(...args){
        super(...args);
        this.components = {
            ...this.components,
            devices: {
                edit: ()=>import("../DeviceEdit.vue"),
            },
        };
    }
}

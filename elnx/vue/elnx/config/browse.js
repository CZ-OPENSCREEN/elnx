import Browse from "@screenx/core/config/browse";

export default class ElnxBrowse extends Browse{

    components = {
        devices: {
            edit: import("../DeviceEdit"),
        },

    }
}

import {inject, computed} from "vue";
import axios from "axios";
import {Cookies, Dialog, Notify} from "quasar";

export default function(cfg, customFilterList, prefiltersOptions){
    function deleteCustomFilter(filter){
        Dialog.create({
            title: "Confirm saved filter set deletion",
            message: `Are you sure you want to delete filter set '${filter.name}'`,
            cancel: true,
        }).onOk(async ()=>{
            const fd = new FormData();
            // const cfg = inject("browseCfg");
            fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
            fd.set("name", filter.name);
            const d = (await axios.post(cfg.value.urls.deleteCustomFilter, fd)).data;
            if (d.deleted) {
                customFilterList.value.splice(customFilterList.value.indexOf(filter), 1);
                Notify.create({
                    message: "Filter set deleted",
                    type: "positive",
                });
            } else {
                alert("Not deleted");
            }
        });
    }

    const prefilterCustomOptions = computed(
        () => {
            const ret = [];
            if (prefiltersOptions.value.length) {
                ret.push({group: 'Prefilters'}, ...prefiltersOptions.value);
            }
            if (customFilterList.value.length) {
                ret.push({group: 'Custom filters'}, ...customFilterList.value);
            }
            return ret;
        }
    );

    return {
        deleteCustomFilter, prefilterCustomOptions
    }
}
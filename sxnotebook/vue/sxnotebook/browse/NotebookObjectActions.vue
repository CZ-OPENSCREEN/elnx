<template>
    <project-actions
        v-bind="$attrs" :object="object" :cfg="cfg" :extra-actions="extraActions"
        :menu="type == 'table'" :type="type"
    />
</template>

<script>
    import {toRefs} from "vue";
    import axios from "axios";
    import {Cookies} from "quasar";

    import ProjectActions from "@screenx/core/browse/rows/ProjectActions";
    import {asyncTasks} from "@screenx/core/utilsAsync";

    import {archiveNotebooks} from "../utils";

    export default {
        components: {ProjectActions},
        props: ["object", "cfg", "type"],
        setup(props){
            const {object, cfg} = toRefs(props);
            const extraActions = [];

            const {add} = asyncTasks();

            extraActions.push({
                name: "subproject",
                label: "Archive notebook",
                icon: "far fa-download",
                cfg: {
                    // type: "a",
                    // href: `${cfg.value.urls.export}?ids=${object.value.pk}&format=zip`
                    async onClick(){
                        archiveNotebooks([object.value.pk]);
                        // const fd = new FormData();
                        // fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                        // fd.set("ids", object.value.pk);
                        // fd.set("format", "zip")
                        // const {async: taskId, name} = (await axios.post(cfg.value.urls.export, fd)).data;
                        // add(taskId, name);
                        // return;
                    }
                },
            })

            return {
                extraActions
            }
        }
    }

</script>

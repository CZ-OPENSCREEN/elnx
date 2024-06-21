<template>
    <project-actions
        v-bind="$attrs" :object="object" :cfg="cfg" :extra-actions="extraActions"
        :menu="type == 'table'" :type="type"
    />
</template>

<script>
    import {toRefs} from "vue";

    import ProjectActions from "@screenx/core/browse/rows/ProjectActions";

    export default {
        components: {ProjectActions},
        props: ["object", "cfg", "type"],
        setup(props){
            const {object, cfg} = toRefs(props);
            const extraActions = [];

            extraActions.push({
                name: "subproject",
                label: "Archive notebook",
                icon: "far fa-download",
                cfg: {
                    type: "a",
                    href: `${cfg.value.urls.export}?ids=${object.value.pk}&format=zip`
                },
            })

            return {
                extraActions
            }
        }
    }

</script>

<template>
    <object-actions
        v-bind="$attrs" :object="object" :cfg="cfg" :extra-actions="extraActions"
        :menu="type == 'table'" :type="type"
    />
</template>

<script>
    import {toRefs} from "vue";

    import ObjectActions from "@screenx/core/components/browse/ObjectActions.vue";

    export default {
        components: {ObjectActions},
        props: ["object", "cfg", "type"],
        setup(props){
            const {object, cfg} = toRefs(props);
            const extraActions = [];
            if(cfg.value.subprojects){
                extraActions.push({
                    name: "subproject",
                    label: "Add subproject",
                    icon: "fa fa-plus",
                    color: "positive",
                    cfg: {
                        type: "a",
                        href: `${cfg.value.urls.add}?parent_project=${object.value.pk}`
                    },
                    filter(){
                        return cfg.value.permissions.add;
                    }
                })
            }
            return {
                extraActions
            }
        }
    }
    
</script>
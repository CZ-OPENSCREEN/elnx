<template>
    <screenx-template>
        <template #page>
            <edit-template
                @submitted="submitted"
                @cacel="cancel"
                v-bind="$attrs"
                :object-id="objectId"
            />
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs} from "vue";
    import {urls} from "@screenx/core/utils.js";

    import EditTemplate from "./EditTemplate.vue";

    export default {
        components: {
            EditTemplate,
        },
        props: {
            objectId: Number,
        },
        setup(props, {attrs}){
            const {objectId} = toRefs(props);

            function submitted(res){
                window.location = res.url;
            }
            async function cancel(){
                // const cancelUrl = ref("");
                const readonly = ref(false);

                let cancelUrlName;
                if (!attrs.templateComponent && objectId.value) {
                    cancelUrlName = ["templates:detail", [objectId.value]];
                } else {
                    cancelUrlName = ["templates:browse"];
                }

                urls(...cancelUrlName).then(u => {
                    window.localtion = u;
                });
            }

            return {
                submitted, cancel
            }
        }
    }
</script>
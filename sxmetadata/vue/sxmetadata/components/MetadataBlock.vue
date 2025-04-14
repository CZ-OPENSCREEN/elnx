<script>
import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
import {ref, toRefs} from "vue";

export default {
    name: "MetadataBlock",
    components: {
        MetadataDescription
    },
    //emits: ["submitted"],
    props: {
        template: Object,
    },
    setup(props, {}) {
        const mdref = ref(null);
        const {template} = toRefs(props);

        function validate() {
            return mdref.value.validate();
        }

        function save() {
            const data = mdref.value.save();
            return {...template.value, data: data};
        }

        return {validate, save, mdref,}
    }
}
</script>

<template>
    <div class="sx-object-section q-mt-md q-pt-md" style="border-top: dashed #a2a2a2 1px">
        <div class="sx-object-title">
            {{ template.name }}
        </div>
        <div class="d-grid grid-md-col-2 grid-gap-1 q-py-md">
            <metadata-description :init-data="template.data" ref="mdref" />
        </div>
    </div>
</template>

<style scoped>

</style>
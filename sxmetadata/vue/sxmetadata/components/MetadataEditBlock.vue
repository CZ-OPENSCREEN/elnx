<script>
import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
import {ref, toRefs, computed} from "vue";

export default {
    name: "MetadataBlock",
    components: {
        MetadataDescription
    },
    props: {
        template: Object,
        metadata: Object,
        edit: {
            type: Boolean,
            default: true,
        },
        edit_template: {
            type: Boolean,
            default: false,
        },
        add_field: {
            type: Boolean,
            default: true,
        },
        readonly: {
            type: Boolean,
            default: false,
        },
    },
    setup(props, {}) {
        const mdref = ref(null);
        const {template, metadata} = toRefs(props);
        function validate() {
            return mdref.value.validate();
        }

        function save() {
            const data = mdref.value.save();
            return {...template.value, data: data};
        }

        const md = computed(()=> {
            const updatedTemplate = structuredClone(template.value);

            for (const d of metadata.value.data) {
                let found = false
                for (const old_d of updatedTemplate.data) {

                    if (old_d.name.ontology && d.name.ontology) {
                        if ((old_d.name.value[0].label == d.name.value[0].label) &&
                            (old_d.name.value[0].ontology == d.name.value[0].ontology)) {
                                old_d.value = d.value;
                                found = true;
                            }
                    }
                    else if ((old_d.name.value == d.name.value) &&
                             (old_d.type == d.type)) {
                        old_d.value = d.value;
                        found = true;
                    }
                }
                if (!found) {
                    d.not_in_template=true;
                    updatedTemplate.data.push(d);
                }
            }
            return updatedTemplate;
        });

        return {validate, save, mdref, md}
    }
}
</script>

<template>
    <div class="sx-object-section q-mt-md q-pt-md" style="border-top: dashed #a2a2a2 1px">
        <div class="sx-object-title">
            {{ md.name }}
        </div>
        <div class="d-grid grid-gap-1 q-py-md">
            <metadata-description
                :init-data="md.data"
                :edit="edit"
                :readonly="readonly"
                :edit_template="edit_template"
                :add_field="add_field"
                ref="mdref" />
        </div>
    </div>
</template>

<style scoped>

</style>

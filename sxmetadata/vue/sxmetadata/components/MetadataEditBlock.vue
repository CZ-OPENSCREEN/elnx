<script>
import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
import {ref, toRefs, computed} from "vue";

export default {
    name: "MetadataBlock",
    components: {
        MetadataDescription
    },
    props: {
        // template: Object,
        // metadata: Object,
        edit: {
            type: Boolean,
            default: true,
        },
        // edit_template: {
        //     type: Boolean,
        //     default: false,
        // },
        // add_field: {
        //     type: Boolean,
        //     default: true,
        // },
        name: String,
        readonly: {
            type: Boolean,
            default: false,
        },
    },
    // emits: ["update:modelValue"],
    setup(props) {
        // const mdref = ref(null);
        // const {template, metadata} = toRefs(props);
        // function validate() {
        //     return mdref.value.validate();
        // }

        // function save() {
        //     const data = mdref.value.save();
        //     return {...template.value, data: data};
        // }

        // console.log(template.value, metadata.value);
        // const md = computed(()=> {
        //     const updatedTemplate = structuredClone(template.value);

        //     for (const d of metadata.value) {
        //         let found = false
        //         for (const oldD of updatedTemplate.data) {

        //             if (oldD.name.ontology && d.name.ontology) {
        //                 if ((oldD.name.value[0].label == d.name.value[0].label) &&
        //                     (oldD.name.value[0].ontology == d.name.value[0].ontology)) {
        //                         oldD.value = d.value;
        //                         found = true;
        //                     }
        //             }
        //             else if ((oldD.name.value == d.name.value) &&
        //                      (oldD.type == d.type)) {
        //                 oldD.value = d.value;
        //                 found = true;
        //             }
        //         }
        //         if (!found) {
        //             d.notInTemplate = true;
        //             updatedTemplate.data.push(d);
        //         }
        //     }
        //     return updatedTemplate.data;
        // });

        // return {/* validate, save, mdref, */ md}
    }
}
</script>

<template>
    <div class="sx-object-section q-mt-md q-pt-md" style="border-top: dashed #a2a2a2 1px">
        <div class="sx-object-title">
            {{ name }}
        </div>
        <div class="d-grid grid-gap-1 q-py-md">
                <!-- :init-data="md.data" -->
            <metadata-description
                :edit="edit"
                :readonly="readonly"
                v-bind="$attrs"
            />
                <!-- ref="mdref" -->
                <!-- :edit_template="edit_template"
                :add_field="add_field" -->
        </div>
    </div>
</template>

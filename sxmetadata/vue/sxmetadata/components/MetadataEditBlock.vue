<script>
import MetadataDescription from "@screenx/sxmetadata/components/MetadataDescription";
import {ref, toRefs, computed} from "vue";

export default {
    name: "MetadataEditBlock",
    components: {
        MetadataDescription
    },
    props: {
        edit: {
            type: Boolean,
            default: true,
        },
        name: String,
        readonly: {
            type: Boolean,
            default: false,
        },
        mandatory: {
          type: Boolean,
          default: false,
        },
    },
    emits: ["update:removeBlock"],
    setup(props, {emit}) {
        const md = ref(null);

        function validate(){
            return md.value.validate();
        }

        return {
            validate, md
        }
    }
}
</script>

<template>
    <div class="sx-object-section q-mt-md q-pt-md" style="border-top: dashed #a2a2a2 1px">
        <div class="sx-object-title">
            {{ name }}
            <q-btn v-if="!mandatory" icon="fa fa-minus-square" flat dense
                    @click="$emit('update:removeBlock', $event)">
                <q-tooltip>Remove metadata block</q-tooltip>
            </q-btn>
        </div>

        <div class="d-grid grid-gap-1 q-py-md">
            <metadata-description
                :edit="edit"
                :readonly="readonly"
                v-bind="$attrs"
                ref="md"
            />
        </div>
    </div>
</template>

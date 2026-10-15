<template>
     <!-- <q-toggle
        v-if="deletable" icon="sym_o_close" :name="`${prefix}-DELETE`"
        color="negative"
        :modelValue="modelValue"
        @update:modelValue="$emit('update:modelValue', $event)"
    >
        <q-tooltip>Delete</q-tooltip>
    </q-toggle> -->
    <template v-if="deletable">
        <q-btn @click="$emit('update:modelValue', !modelValue)" icon="sym_o_close" :color="modelValue ? 'negative' : 'secondary'" v-bind="$attrs">
            <q-tooltip>{{modelValue ? "Will be deleted. Click to undo deletion." : "Mark for deletion"}}</q-tooltip>
        </q-btn>
        <input type="checkbox" class="hidden" :name="`${prefix}-DELETE`" :checked="modelValue" >
    </template>
    <q-btn @click="$emit('deleteForm', index)" icon="sym_o_close" color="primary" v-else>
        <q-tooltip>Remove</q-tooltip>
    </q-btn>
</template>

<script>
    import {hasKey} from "../../utils.js";

    export default{
        props: {
            data: Object,
            prefix: String,
            index: Number,
            modelValue: Boolean,
            pk: {
                type: String,
                default: "id"
            }
        },
        emits: ["update:modelValue", "deleteForm"],
        computed: {
            deletable(){
                return hasKey(this.data, "DELETE");
            }
        }
    }
</script>

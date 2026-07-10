<template>
     <!-- <q-toggle
        v-if="deletable" icon="fa fa-times" :name="`${prefix}-DELETE`"
        color="negative"
        :modelValue="modelValue"
        @update:modelValue="$emit('update:modelValue', $event)"
    >
        <q-tooltip>Delete</q-tooltip>
    </q-toggle> -->
    <template v-if="deletable">
        <q-btn @click="$emit('update:modelValue', !modelValue)" icon="fa fa-times" :color="modelValue ? 'negative' : 'secondary'" v-bind="$attrs">
            <q-tooltip>{{modelValue ? "Will be deleted. Click to undo deletion." : "Mark for deletion"}}</q-tooltip>
        </q-btn>
        <input type="checkbox" class="hidden" :name="`${prefix}-DELETE`" :checked="modelValue" >
    </template>
    <q-btn @click="$emit('deleteForm', index)" icon="fa fa-times" color="primary" v-else>
        <q-tooltip>Remove</q-tooltip>
    </q-btn>
</template>

<script>
    import {hasKey} from "@screenx/core/utils.js";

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

<template>
    <q-select
        v-model="selected"
        :options="options"
        :label="label"
        :loading="loading"
        @filter="filterFn"
        @filter-abort="abortFilterFn"
        @update:modelValue="emit_update"
        @virtual-scroll="onScroll"
        stack-label
    >
    <template v-slot:selected>
        <a v-if="modelValue" :href="modelValue.detail_url" @click.stop="">{{ modelValue._label }}</a>
        <span v-else></span>
    </template>
    <template v-slot:no-option>
      <q-item>
        <q-item-section class="text-grey">
          No options
        </q-item-section>
      </q-item>
    </template>
  </q-select>
</template>

<script type="text/javascript">
    import useLazyLoading from '@screenx/core/composables/lazyLoading.js';

    export default {
        props: {
            modelValue: {
                type: Object,
                default: null,
            },
            url: {
                type: String,
            },
            label: {
                type: String,
            },
        },

        emits: ['update:modelValue'],

        

        setup(props, context){
            const {
                loading,
                selected,
                options,
                abortFilterFn,
                downloadOptions,
                filterFn,
                onScroll,
                clearSelection
            } = useLazyLoading(props.modelValue, props.url);

            const emit_update = () => {
                context.emit('update:modelValue', selected.value);
            };

            const followLink = () => {
                window.location.href = props.modelValue.detail_url;
            };

            return {
                loading,
                selected,
                options,
                abortFilterFn,
                downloadOptions,
                filterFn,
                onScroll,
                clearSelection,
                emit_update,
                followLink
            }
        }
    }


</script>
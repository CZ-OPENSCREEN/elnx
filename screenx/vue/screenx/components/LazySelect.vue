<template>
  <q-select
    v-model="selected"
    :options="options"
    :label="label"
    @filter="filterFn"
    @filter-abort="abortFilterFn"
    @update:modelValue="emit_update"
    @virtual-scroll="onScroll"
    stack-label
  >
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
            autoSelect: {
                type: Boolean,
                default: false
            }
        },

        emits: ['update:modelValue'],

        

        setup(props, context){
            const {
                initialized,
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

            async function autoLoad() {
                if (!initialized.value && !loading.value) {
                    loading.value = true;
                    await downloadOptions();
                    if (initialized.value == false && props.autoSelect) {
                        selected.value = options.value[0];
                        initialized.value = true;
                    }
                    loading.value = false;
                    emit_update();
                }
            }

            if (props.autoSelect) {
                autoLoad();
            }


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
            }
        }
    }
</script>
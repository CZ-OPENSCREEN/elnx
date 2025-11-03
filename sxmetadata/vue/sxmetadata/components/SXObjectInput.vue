<script>
  import { ref, toRefs, onMounted, watch } from 'vue'
  import axios from 'axios'
  import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";

  export default {
  name: "SXObjectInput",
  components: {ModelAutocomplete},
  props: {
    modelValue: Object
  },
  setup(props) {
    const {modelValue} = toRefs(props);

    const selectedModel = ref(modelValue.value.contentType);
    const selected = ref(null);
    const modelField = ref({});
    const modelOptions = ref([]);
    const loading = ref(false);

    if (modelValue.value.value) {
      modelField.value.modelValue = modelValue.value.value;
    }


    const options = ref([]);

    onMounted(async () => {
      loading.value = true
      try {
        const response = await axios.get('/api/contenttypes/?can_be_metadated=true') //TODO get url
        modelOptions.value = response.data.results.map(item => ({  //TODO potentially more result pages in next attribute
          label: item.model,
          value: item.id,
          ...item
        }))
      } catch (error) {
        console.error('Failed to load options:', error)
      } finally {
        loading.value = false
      }
    });

    watch(selectedModel, async (newModel, oldModel) => {
        if (newModel) {
          modelField.value = {
            model: `${selectedModel.value.app_label}.${selectedModel.value.model}`,
            url: "/model_autocomplete",
            modelValue: modelValue.value.modelValue,
            "onUpdate:modelValue": (v) => {
              modelField.value.modelValue = v;
              modelValue.value.contentType = selectedModel;
              modelValue.value.value = {pk: v.value, label: v.label, _label: v.label};
            },
          }
        }
    });

    return {selectedModel, selected, modelOptions, loading, options, modelField}
  }
}
</script>

<template>
  <div>
    <q-select
      :loading="loading"
      v-model="selectedModel"
      :options="modelOptions"
    />
    <model-autocomplete v-if="selectedModel" v-bind="modelField">
    </model-autocomplete>
  </div>
</template>

<style scoped>

</style>
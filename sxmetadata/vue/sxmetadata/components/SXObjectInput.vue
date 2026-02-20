<script>
  import { ref, toRefs, onMounted, watch } from 'vue'
  import axios from 'axios'
  import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";

  export default {
  name: "SXObjectInput",
  components: {ModelAutocomplete},
  props: {
    modelValue: Object
  },
  setup(props) {
    const {modelValue} = toRefs(props);

    const selectedModel = ref({...modelValue.value.contentType});

    const modelField = ref({
      modelValue: {pk: modelValue.value.pk, label: modelValue.value.label},
      model: selectedModel.value
        ? `${selectedModel.value.app_label}.${selectedModel.value.model}`
        : "",
      url: "/model_autocomplete",
      "onUpdate:modelValue": (v) => {
          modelField.value.modelValue = v;
          modelValue.value.contentType = selectedModel.value;
          modelValue.value.pk = v.value;
          modelValue.value.label = v.label;
        },
    });

    const modelOptions = ref([]);
    const loading = ref(false);

    onMounted(async () => {
      loading.value = true
      try {
        const response = await axios.get('/api/contenttypes/?can_be_metadated=true') //TODO get url
        modelOptions.value = response.data.results.map(item => ({  //TODO potentially more result pages in next attribute
          label: item.model,
          value: item.id,
          ...item
        }))
        const initial = modelValue.value.contentType;
        if (initial) {
          const match = modelOptions.value.find(o => o.id === initial.id || o.value === initial.id);
          selectedModel.value = match || null;
        }
      } catch (error) {
        console.error('Failed to load options:', error)
      } finally {
        loading.value = false
      }
    });

    watch(selectedModel, (newModel) => {
      if (!newModel) return;

      modelField.value.model = `${newModel.app_label}.${newModel.model}`;
      modelField.value.url = "/model_autocomplete";
      modelField.value.modelValue = {
        value: modelValue.value.pk,
        label: modelValue.value.label
      };

      modelField.value["onUpdate:modelValue"] = (v) => {
        modelField.value.modelValue = v;
        modelValue.value.contentType = newModel;
        if(v !== null){
          modelValue.value.pk = v.value;
          modelValue.value.label = v.label;
        }
      };
    });

    return {selectedModel, modelOptions, loading, modelField}
  }
}
</script>

<template>
    <q-select
      label="SXObject Type"
      dense
      class="custom-field"
      :loading="loading"
      v-model="selectedModel"
      :options="modelOptions"
      map-options
    />
    <model-autocomplete v-if="selectedModel"
      dense
      class="custom-field"
      v-bind="modelField"
    />
</template>

<style scoped>

  .custom-field {
    min-width: 145px;
    height: 3rem;
  }

</style>
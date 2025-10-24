<script>
import OntologyChip from "@screenx/sxmetadata/components/OntologyChip";
export default {
  name: "MetadataBlock",
  props: {
    metadata: Object
  },
  components: {OntologyChip},
  setup(props, context) {
    return {};
  }
}
</script>

<template>
  <div class="sx-object-section" v-if="metadata.data.length > 0">
      <div class="sx-object-title">
          <div class="left">
              <!--i class="fal fa-microscope"></i-->
              <!-- img class="icon" :src="icons.device" alt=""-->
              {{metadata.name}}
          </div>
      </div>
      <q-card class="q-pb-sm">
          <div class="sx-table">
              <div class="sx-row" v-for="m in metadata.data">
                  <div class="sx-label" v-if="m.name.ontology">
                      <ontology-chip dense :data="m.name.value[0]"></ontology-chip>
                  </div>
                  <div class="sx-label" v-else>{{m.name.value}}</div>
                  <div class="sx-value" v-if="m.type == 'Ontology'">
                      <ontology-chip dense v-for="d in m.value.value" :data="d"></ontology-chip>
                  </div>
                  <div class="sx-value" v-else-if="m.type == 'Link'">
                      <a :href="m.value.value.url" target="_blank">
                        {{m.value.value.label}}
                        <q-icon name="fas fa-external-link"></q-icon>
                      </a>
                  </div>
                  <div class="sx-value" v-else>{{m.value.value}}</div>
              </div>
          </div>
      </q-card>
  </div>
</template>

<style scoped>

</style>

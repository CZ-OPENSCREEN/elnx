<script>
import OntologyChip from "@screenx/sxmetadata/components/OntologyChip";
import {urls} from "@screenx/core/utils";
import {ref, toRefs} from 'vue';

export default {
  name: "MetadataBlock",
  props: {
    metadata: Object,
    showTitle: {
      type: Boolean,
      default: true
    },
    title: "String"
  },
  components: {OntologyChip},
  setup(props, context) {
    // const urlmap = ref({});
    // onMounted(
    //     async () => {
    //       urlmap.value = await urls([
    //           ['projects:detail', ['0000']],
    //           ['experiments:detail', ['0000']]
    //         ]
    //       );
    //     }
    // );
    // return {urlmap};
  }
}
</script>

<template>
  <div class="sx-object-section" v-if="metadata.length > 0">
      <div v-if="showTitle" class="sx-object-title">
          <div class="left">
              <!--i class="fal fa-microscope"></i-->
              <!-- img class="icon" :src="icons.device" alt=""-->
              {{title}}
          </div>
      </div>
      <q-card class="q-pb-sm">
          <div class="sx-table">
              <div class="sx-row" v-for="m in metadata">
                  <div class="sx-label" v-if="m.name.ontology">
                      <ontology-chip dense :data="m.name.value[0]"></ontology-chip>
                  </div>
                  <div class="sx-label" v-else>{{m.name.value}}</div>
                  <div class="sx-value" v-if="m.type == 'Ontology'">
                      <ontology-chip dense v-for="d in m.value.value" :data="d"></ontology-chip>
                  </div>
                  <div class="sx-value" v-else-if="m.type == 'Link'">
                      <a :href="m.value.value.url" target="_blank" v-if="m.value.value.url || m.value.value.label">
                        {{m.value.value.label}}
                        <q-icon name="fas fa-external-link"></q-icon>
                      </a>
                  </div>
                  <!--div class="sx-value" v-else-if="m.type == 'SXObject'">
                    <a target="_blank" :href="(m.value.value.contentType=='project'?urlmap[0]:urlmap[1]).replace('0000',m.value.value.pk)" v-if="urlmap.length==2">
                      {{m.value.value.label}}
                    </a>
                  </div-->
                  <div class="sx-value" v-else-if="m.type == 'Boolean'">{{m.value.value}}</div>
                  <div class="sx-value" v-else>
                    {{m.value.value}}
                    <template v-if="m.unit">
                        {{m.unit.value}}
                    </template>
                  </div>
              </div>
          </div>
      </q-card>
  </div>
</template>

<style scoped>

</style>

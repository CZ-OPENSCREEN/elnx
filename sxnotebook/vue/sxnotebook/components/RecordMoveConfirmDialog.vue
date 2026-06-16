<template>
  <q-dialog ref="dialogRef" @hide="onDialogHide">
    <q-card class="q-dialog-plugin">
      <q-card-section>
        Do you really wish to move {{props.ids.length}} selected record{{props.ids.length == 1 ? '' : 's'}} to

        <template v-if="collection?.name != null">
            collection <b>{{props.collection.name}}</b>
        </template>
        <template v-else>
            project <b>{{props.project.name}}</b>
        </template>
      </q-card-section>

      <q-card-actions align="right">
        <q-btn flat color="negative" label="Cancel" @click="onDialogCancel" />
        <q-btn flat color="secondary" label="Yes, continue moving" @click="onDialogOK('continue')" />
        <q-btn flat color="primary" label="Yes, finish" @click="onDialogOK('finish')" />
      </q-card-actions>
    </q-card>
  </q-dialog>
</template>

<script setup>
  // See https://quasar.dev/quasar-plugins/dialog/#sfc-with-script-setup-and-composition-api-variant
  import { useDialogPluginComponent } from 'quasar'

  const props = defineProps({
    ids: Array,
    collection: Object,
    project: Object,
  })

  defineEmits([
    ...useDialogPluginComponent.emits
  ])

  const { dialogRef, onDialogHide, onDialogOK, onDialogCancel } = useDialogPluginComponent()
</script>

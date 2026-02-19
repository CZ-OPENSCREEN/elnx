<template>
    <div class="cursor-pointer">
        <q-icon name="fas fa-plus" @click="prompt = true; cleanObject();"></q-icon>
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                    <div class="text-h6">Select {{label}}
                        <q-btn-toggle size="sm"
                            v-model="select"
                            toggle-color="primary"
                            :options="[
                            {label: 'Select', value: true},
                            {label: 'Create', value: false},
                            ]"
                            @update:model-value="cleanObject();"
                        />
                    </div>
                </q-card-section>

                <q-card-section v-if="select"  class="q-pt-none">
                    <lazy-select v-model="object" :label="selectLabel" :url="url" />
                </q-card-section>

                <q-card-section v-if="!select" class="q-pt-none">
                    <q-input v-for="(field, index) in fields" v-model="object[field.name]" :label="field.label" :key="index" />
                </q-card-section>

                <q-card-actions align="right" class="text-primary">
                  <q-btn flat label="Cancel" v-close-popup />
                  <q-btn flat label="Confirm" @click="returnObject()" v-close-popup />
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<script type="text/javascript">
import { ref } from 'vue';
import LazySelect from "@screenx/core/components/LazySelect.vue";


export default {
    components: {LazySelect},
    props: ['label', 'fields', 'url', 'selectLabel'],

    setup(props, context) {
        const select = ref(true);
        const prompt = ref(false);
        
        const object = ref(null);

        const cleanObject = () => {
            if (select.value) {
                object.value = null;
            } else {
                object.value = {};
                props.fields.forEach((field)=>{object.value[field.name] = ""});
            }
        };
        
        const returnObject = () => {
            context.emit('newItem', {...object.value});
        }
        return {
            object,
            prompt,
            cleanObject,
            returnObject,
            select,
        }
    },
    emits: ['newItem'],
}


</script>

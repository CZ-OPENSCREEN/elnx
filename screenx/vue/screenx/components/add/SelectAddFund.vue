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
                    <q-input v-model="object[fields.code.name]" :label="fields.code.label" />
                    <q-input v-model="object[fields['provider'].name]" :label="fields['provider'].label" />
                    <q-input v-model="object.start" mask="date" :rules="['date']">
                        <template v-slot:append>
                            <q-icon name="fas fa-calendar" class="cursor-pointer">
                              <q-popup-proxy cover>
                                <q-date v-model="object.start"></q-date>
                              </q-popup-proxy>
                            </q-icon>
                        </template>
                    </q-input>
                    <q-input v-model="object[fields['description'].name]" :label="fields['description'].label" />
                    <q-input v-model="object[fields['url'].name]" :label="fields['url'].label" />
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
import LazySelect from "@screenx/core/components/LazySelect";
import { date } from 'quasar';


export default {
    components: {LazySelect},
    props: ['label', 'url', 'selectLabel'],

    setup(props, context) {
        const select = ref(true);
        const prompt = ref(false);
        const range = ref({});
        const fields = ref({
            code: {name: 'code', label: 'Fund number'},
            provider: {name: 'provider', label: 'Provider'},
            programme: {name: 'programme', label: 'Programme'},
            start: {name: 'start', label: 'Start'},
            end: {name: 'end', label: 'End'},
            description: {name: 'description', label: 'Description'},
            url: {name: 'url', label: 'URL'}
        });
        const object = ref(null);

        const cleanObject = () => {
            if (select.value) {
                object.value = null;
            } else {
                object.value = {};
                Object.keys(fields.value).forEach((field)=>{object.value[fields[field].name] = ""});
                object.value.start = Date.now();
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
            fields,
            range
        }
    },
    emits: ['newItem'],
}


</script>

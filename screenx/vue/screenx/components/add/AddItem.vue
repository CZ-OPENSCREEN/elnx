<template>
    <div class="cursor-pointer">
        <q-icon name="fas fa-plus" @click="prompt = true; cleanObject();"></q-icon>
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Add {{label}}</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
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
import { ref, reactive } from 'vue';


export default {
    props: ['label', 'fields'],

    setup(props, context) {
        const object = reactive(props.fields.reduce(function(acc, cur, i) {
          acc[cur.name] = "";
          return acc;
        }, {}));
        const cleanObject = () => {props.fields.forEach((field)=>{object[field.name] = ""})};
        const prompt = ref(false);
        const returnObject = () => {
            context.emit('newItem', {...object});
        }
        return {
            object,
            prompt,
            cleanObject,
            returnObject,
        }
    },
    emits: ['newItem'],
}


</script>

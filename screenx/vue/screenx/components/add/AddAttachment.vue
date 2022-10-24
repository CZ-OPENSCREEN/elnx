<template>
    <div>
        <q-icon name="fas fa-plus" @click="prompt = true; cleanObject()" class="cursor-pointer" />
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Add attachment</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
                    <q-select label="Type" :options="options" v-model="type" ref="select" />
                    <q-file label="File" v-model="file" ref="file" />
                </q-card-section>

                <q-card-actions align="right" class="text-primary">
                  <q-btn flat label="Cancel" v-close-popup />
                  <q-btn flat label="Attach" @click="submitFiles()" v-close-popup />
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<script type="text/javascript">
    import { ref } from 'vue';
    import axios from "axios";


    export default {

        props: ["options"],
        emits: ["attached"],

        data() {
            return {
                prompt: false,
                type: "",
                file: null,
            }
        },

        methods: {
            submitFiles(){
                let formData = new FormData();
                formData.append('file', this.file);
                formData.append('type', this.type);
                this.$emit("attached", formData);
            },
            cleanObject() {
                this.type=null;
                this.file = null;
            },
        }


    }


</script>
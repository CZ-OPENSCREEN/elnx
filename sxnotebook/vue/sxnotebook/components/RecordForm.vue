<template>
    <form ref="formEl">
        <q-input 
            outlined dense
            v-bind="fields.label"
            class="bg-sx-white q-mt-sm q-mb-md"/>
        
        <div class="sx-form d-grid grid-md-col-3 grid-gap-1">
            <q-editor
                :model-value="fields.text.modelValue"
                @update:modelValue="fields.text['onUpdate:modelValue']"
                class="grid-md-col-span-2"
            />
            <input type="hidden" :name="fields.text.name" :value="fields.text.modelValue">
            <div class="d-grid grid-gap-05">
                <q-uploader 
                    outlined
                    flat
                    class="full-width"
                    label="Drag & drop files here"
                    style="border: solid #d2d2d2 1px"
                    auto-upload
                    multiple
                    batch
                    max-files="5"
                    :url="uploadUrl"
                    :form-fields="[{
                        name: 'csrfmiddlewaretoken',
                        value: csrf,
                    }]"
                    field-name="files"
                    v-model="files"
                />
                
                <q-file v-model="camera"
                    bg-color="sx-dark-blue"
                    label-color="white"
                    label="Use camera"
                    rounded
                    :capture="'environment'"
                    :accept="'image/*'"
                >
                    <template v-slot:prepend>
                      <q-icon color="white" class="q-pl-md" name="fas fa-camera" @click.stop.prevent />
                    </template>
              </q-file>
            </div>
        </div>

        <div class="flex justify-end q-pt-sm q-mt-md" style="border-top: solid #d2d2d2 1px">
            <div class="flex grid-gap-05">
                <q-btn color="sx-black" icon="fas fa-times-circle" label="Cancel" @click="$emit('cancel')" />
                <q-btn color="accent" @click="saveEntry" icon="fas fa-check-circle" label="Save" />
            </div>
        </div>
    </form>
</template>

<script>
    import {ref, toRefs} from "vue";
    import {Cookies} from "quasar";
    import axios from "axios";
    import {form} from "@maddogcz/djangoforms";
    import {urls} from "@screenx/core/utils";

    export default {
        props: ["form", "project", "collection"],
        emits: ["cancel", "added"],
        setup(props, {emit}){
            const {form: recForm, project, collection} = toRefs(props);
            const {data, fieldsCfg, errors, getErrors} = form(recForm);
            const formEl = ref(null);
            const uploadUrl = ref("");
            urls("notebook:upload-file").then(u=>{
                uploadUrl.value = u;
            });

            const csrf = Cookies.get("csrftoken");

            async function saveEntry(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", csrf);
                let urlName = "project";
                const params = [project.value.pk];
                if(collection.value){
                    urlName = "collection";
                    if(collection.value.slug){
                        urlName = "collection-slug";
                        params.push(collection.value.slug);
                    }
                    else{
                        params.push(collection.value.pk);   
                    }
                }
                const res = (await axios.post(
                    await urls(`notebook:${urlName}`, params), fd
                )).data;
                if(res.status){
                    emit("added", res.object);
                }
                else{
                    errors.value = getErrors(res.form.errors);
                }
            }

            const files = ref([]);

            return {
                fields: fieldsCfg(), camera: ref(null), saveEntry, formEl, uploadUrl, csrf, files,
            }
        },
    }
    
</script>
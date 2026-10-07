<template>
    <div>
        <form ref="formEl" @submit="submit" action="" method="POST" novalidate class="sx-form q-my-lg">
            <div class="d-grid grid-gap-15 sx-form-section form">
                <component
                    v-for="f in flds" :key="f.name" dense
                    :is="f.is" v-bind="f.props"
                ></component>
                <attachment-manager :model="form.model" :pk="objectId" class="q-mt-md" v-if="objectId"></attachment-manager>
            </div>
            <div class="flex justify-end">
                <q-btn size="lg" type="submit" label="submit" color="primary" class="q-mt-lg" :loading="loading"></q-btn>
            </div>
        </form>
    </div>
</template>

<style scoped>
    .form{
        border-top: solid gray 1px;
    }
</style>

<script>
    import {ref, toRefs, defineAsyncComponent, computed, shallowRef} from "vue";
    import {QCheckbox, QInput, QSelect} from "quasar";
    import {form} from "@maddogcz/djangoforms"

    import DateTimeInput from "./DateTimeInput.vue";
    import {hasKey} from "../../utils.js";

    import ConcInput from "./ConcInput.vue";
    import ModelAutocomplete from "./ModelAutocomplete.vue";
    import AttachmentManager from "../AttachmentManager.vue";
    import TagWidget from "./TagWidget.vue";
    import {editFormSubmit} from "./composables.js";
    import {getClass as getBrowse} from "../../config/browse.js";
    // import StructureInput from "@screenx/core/components/forms/StructureInput.vue";


    export default {
        props: {
            form: Object,
            urlEdit:String,
            urlCreate: String,
            objectId: Number,
            noSuccess: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["success"],
        components: {
            DateTimeInput, ModelAutocomplete, AttachmentManager,
            QCheckbox, QInput, QSelect, ConcInput, TagWidget,
        },
        setup(props, {emit}){
            const {form: editForm, objectId, urlCreate, urlEdit, noSuccess} = toRefs(props);
            const {data, errors, getErrors, fieldType, fieldsCfg} = form(editForm);
            const formEl = ref(null);
            const {submit, loading} = editFormSubmit(objectId, formEl, urlCreate, urlEdit, emit, errors, noSuccess);

            const editFields = shallowRef(null)
            getBrowse({module: editForm.value.model.split(".")[0]}).then(b=>editFields.value = b.editFields);

            const fields = fieldsCfg();

            const flds = computed(function(){
                if(!editFields.value){
                    return [];
                }
                const res = [];
                for(const f of editForm.value.field_list){
                    const r = {
                        name: f,
                        props: fields[f],
                    };
                    const ft = fieldType(f);
                    if(hasKey(editFields.value, ft)){
                        r.is = defineAsyncComponent(()=>editFields.value[ft]());
                    }
                    else{
                        r.is = ft;
                    }
                    res.push(r);
                }

                return res;
            });

            return {
                formEl, submit,
                data, errors, getErrors, editForm, loading, flds
            }
        },
    }
</script>

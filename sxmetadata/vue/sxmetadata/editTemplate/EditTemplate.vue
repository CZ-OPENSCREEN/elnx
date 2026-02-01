<template>
    <form ref="formEl" @submit.prevent="submit" id="template-edit-form" novalidate class="sx-form" style="width: calc(100% - 20px);">
        <q-card-section class="sx-form q-pb-xs">
            <div class="bg-grey-3 q-px-md q-pt-sm">
                <div class="metadata-subtitle">Template Details</div>
                <div class="d-grid grid-md-col-4 grid-gap-05" >
                    <q-input dense class="grid-md-col-span-1" v-bind="fields.name" />
                    <!-- :error="Boolean(nameErr)" :error-message="nameErr" :readonly="readonly" -->
                    <q-select
                        dense multiple use-chips
                        v-bind="fields.user_groups" :readonly="readonly"
                    ></q-select>
                    <q-select
                        dense style="width: 300px"
                        v-bind="fields.objecttype"
                        :readonly="readonly" label="Object Type"
                    >
                        <template v-slot:option="scope">
                            <q-item v-bind="scope.itemProps">
                            <q-item-section>
                                <span>
                                    {{ scope.opt.label.split(' (')[0] }}
                                    <span class="text-grey-6 italic">
                                        ({{ scope.opt.label.split(' (')[1]?.replace(')','') }})
                                    </span>
                                </span>
                            </q-item-section>
                            </q-item>
                        </template>

                        <q-tooltip>Choose the type of object this template applies to</q-tooltip>
                    </q-select>
                    <div class="row justify-end items-start">
                        <q-btn class="q-pa-none" color="primary">
                            <q-toggle class="fs-08 q-pr-md" color="sx-green" v-bind="fields.public" :disable="readonly"></q-toggle>
                            <q-toggle class="fs-08 q-pr-md" color="sx-green" v-bind="fields.mandatory" :disable="readonly"></q-toggle>
                        </q-btn>
                    </div>
                </div>
            </div>
            <div class="q-px-md q-pt-md">
                <span class="metadata-subtitle">
                    Metadata Fields
                    <q-tooltip>
                        Define at least 1 metadata field to make this template valid
                    </q-tooltip>
                </span>
                <metadata-description style="border-top: solid #d2d2d2 1px;" edit-template v-model="md"></metadata-description>
            </div>
            <div class="sx-buttons justify-end q-pa-md bg-grey-2">
                <q-btn type="a" color="secondary" label="Back" :href="cancelUrl" :disable="loading"></q-btn>
                <q-btn color="primary" type="submit" label="Save" :loading="loading"/>
            </div>
        </q-card-section>
    </form>
</template>

<style scoped>
    .assayplate + .assayplate{
        border-top: solid #d2d2d2 1px;
    }

    .assayplate:hover{
        background-color: #d2d2d2 !important;
        transition: 0.2s;
    }

    .header{
        padding-top: 1rem;
        position: sticky;
        top: 50px;
        z-index: 50;
        border-bottom: solid gray 1px;
    }

    .sx-object-section{
        margin-top: 1rem;
    }

    .border-bottom{
        border-bottom: solid var(--sx-gray) 1px;
    }

    .mae-tooltip *{
        font-size: 1.2em;
    }

    .sx-object-title{
        font-weight: 500;
        color: white;
        background-color: var(--q-primary);
        padding: 0.25rem 0.5rem;
        width: fit-content;
        border-radius: 2px;
    }

</style>

<style>
    #template-edit-form .field-required .q-field__label::after{
        content: "*";
        color: var(--q-negative);
        padding-left: 0.25rem;
    }
</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, /*inject*/} from "vue";
    import {Cookies, Notify} from "quasar";

    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import OntologySelect from "@screenx/ontology/components/OntologySelect";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import {urls} from "@screenx/core/utils";
    import MetadataDescription from "../components/MetadataDescription.vue";
    // import initData from "@screenx/core/initData";
    import {form as frm} from "@maddogcz/djangoforms";

    export default {
        components: {
            OntologySelect, DialogHeader,
            ModelAutocomplete,
            MetadataDescription,
        },
        name: "EditTemplate",
        emits: ["submitted"],
        props: {
            objectId: {
                type: Number,
                default: null,
            },
            // cfg: Object,
            form: Object,
            noSuccessMessage: {
                type: Boolean,
                default: false,
            },
            template: Object,
            objectType: String,  // force set object type for this form
            // initData: Object,
        },
        setup(props, {emit, attrs}){
            // const $q = useQuasar();
            const {objectId, objectType} = toRefs(props);
            const metadataRefs = ref({});

            const htmlForm = ref(null);
            const mdRef = ref(null);
            const loading = ref(false);
            const cancelUrl = ref("");
            // const selectedGroups = ref([]);
            // const initObj = ref(null);
            // const editId = computed(() => objectId.value);
            const readonly = ref(false);
            // const user = inject("user");

            // const nameErr = ref("");
            // const userGroupErr = ref("");
            // const objectTypeErr = ref("");
            // const REQUIRED_ERROR = "This field is required";

            let cancelUrlName;
            if (!attrs.templateComponent && objectId.value) {
                cancelUrlName = ["templates:detail", [objectId.value]];
            } else {
                cancelUrlName = ["templates:browse"];
            }

            urls(...cancelUrlName).then(u => {
                cancelUrl.value = u;
            });

            const {
                form
            } = toRefs(props);
            const {fieldsCfg, errors, data, fieldType, cfg: fcfg, getErrors} = frm(form);
            const fields = fieldsCfg();
            if(objectType.value && form.value.fields.objecttype.choices?.length){
                data.value.objecttype = form.value.fields.objecttype.choices[0][0];
            }

            const formEl = ref(null);

            async function submit(){
                // ['name', 'user_groups', 'objecttype'].forEach(field => {
                //     validateRequired(field, data.value[field]);
                // });

                if(mdRef.value.validate()){
                    const form_data = new FormData(formEl.value);
                    form_data.append("data", JSON.stringify(mdRef.value.save()));
                    if(objectType.value){
                        form_data.append("objecttype_set", objectType.value);
                    }
                    // form_data.append("name", data.value.name);
                    // form_data.append("objecttype", data.value.objecttype);
                    // form_data.append("public", data.value.public);
                    // data.value.user_groups.forEach(id => form_data.append("user_groups", id));
                    // form_data.append("user", user.pk);
                    // form_data.append("mandatory", data.value.mandatory);


                    const u = await (objectId.value ? urls("templates:edit", [objectId.value]): urls("templates:add", null));
                    const response = (await axios.post(
                        u, form_data, {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    )).data;
                    if(response.status){
                        if(response.messages && response.messages.length){
                            response.messages.forEach(msg => {
                                Notify.create({
                                    message: msg.text,
                                    type: msg.level === "success" ? "positive" : undefined,
                                });
                            });
                        }
                        response.errors = getErrors();
                        emit("submitted", response.data);
                    }
                    else{
                        errors.value = getErrors(response.form.errors);
                        // if(response.errors && response.errors.length) {
                        //     response.errors.forEach(err => {
                        //         Notify.create({
                        //             message: err,
                        //             type: "negative",
                        //         });
                        //     });
                        // }

                    }
                }
            }

            // function validateRequired(fieldName, value){
            //     const isEmpty = value === null || (Array.isArray(value) && value.length === 0) || (typeof value === 'string' && value.trim() === "");
            //     const errorRef = {
            //         'name': nameErr,
            //         'user_groups': userGroupErr,
            //         'objecttype': objectTypeErr
            //     }[fieldName];

            //     errorRef.value = isEmpty ? REQUIRED_ERROR : "";
            // }

            const md = ref([]);

            return {
                loading, htmlForm, cancelUrl, readonly, // nameErr, userGroupErr, objectTypeErr,
                /* selectedGroups, editId,*/ submit, mdRef, fields, data, metadataRefs, formEl, md,
            }
        },
    }
</script>
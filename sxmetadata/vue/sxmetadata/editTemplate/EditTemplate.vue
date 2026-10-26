<template>
    <form ref="formEl" @submit.prevent="submit" id="template-edit-form" novalidate style="width: calc(100% - 20px);">
        <q-card-section class="q-pb-xs">
            <div class="bg-grey-3 q-px-md q-py-sm">
                <div class="metadata-subtitle">Template Details</div>
                <div class="d-grid grid-md-col-4 grid-gap-05" >
                    <q-input dense class="grid-md-col-span-1" bg-color="white" :readonly="readonly" v-bind="fields.name" outlined />
                    <q-select
                        dense multiple use-chips outlined bg-color="white"
                        v-bind="fields.user_groups" :readonly="readonly"
                    ></q-select>
                    <q-select
                        dense style="width: 300px" outlined
                        v-bind="fields.objecttype" bg-color="white"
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
                    <!-- <div class="row justify-end items-start">
                        <q-btn class="q-pa-none" color="primary">
                            <q-toggle class="fs-08 q-pr-md" color="sx-green" v-bind="fields.public" :disable="readonly"></q-toggle>
                            <q-toggle class="fs-08 q-pr-md" color="sx-green" v-bind="fields.mandatory" :disable="readonly"></q-toggle>
                        </q-btn>
                    </div> -->
                </div>
            </div>
            <div class="q-px-md q-pt-md">
                <span class="metadata-subtitle">
                    Metadata Fields
                    <q-tooltip>
                        Define at least 1 metadata field to make this template valid
                    </q-tooltip>
                </span>
                <metadata-description :readonly="readonly" style="border-top: solid #d2d2d2 1px;" edit-template ref="mdRef" v-model="metadata"></metadata-description>
            </div>
            <div class="sx-buttons justify-end q-pa-md bg-grey-2" v-if="!readonly">
                <!-- <q-btn type="a" color="secondary" label="Back" @click="$emit('cancel')" :disable="loading"></q-btn> -->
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
    import {ref, toRefs, useTemplateRef} from "vue";
    import {Cookies, Notify} from "quasar";

    import OntologySelect from "@screenx/ontology/components/OntologySelect.vue";
    import {urls, deepFreeze} from "@screenx/core/utils.js";
    import MetadataDescription from "../components/MetadataDescription.vue";
    import {form as frm} from "@maddogcz/djangoforms";
    import {exportMetadata, templateMetadataCombine} from "../components/utils.js";

    export default {
        components: {
            OntologySelect,
            MetadataDescription,
        },
        name: "EditTemplate",
        emits: ["submitted", "cancel", "success"],
        props: {
            objectId: Number,
            form: Object,
            noSuccessMessage: {
                type: Boolean,
                default: false,
            },
            template: Object,
            objectType: String,  // force set object type for this form
            readonly: {
                default: false,
                type: Boolean,
            }
        },
        setup(props, {emit/*, attrs*/}){
            const {objectId, objectType} = toRefs(props);
            const metadataRefs = ref({});

            const htmlForm = ref(null);
            const mdRef = useTemplateRef("mdRef");
            const loading = ref(false);
            // const cancelUrl = ref("");
            // const readonly = ref(false);

            // let cancelUrlName;
            // if (!attrs.templateComponent && objectId.value) {
            //     cancelUrlName = ["templates:detail", [objectId.value]];
            // } else {
            //     cancelUrlName = ["templates:browse"];
            // }

            // urls(...cancelUrlName).then(u => {
            //     cancelUrl.value = u;
            // });

            const {
                form
            } = toRefs(props);
            const {fieldsCfg, errors, data, fieldType, cfg: fcfg, getErrors} = frm(form);
            const fields = fieldsCfg();
            if(objectType.value && form.value.fields.objecttype.choices?.length){
                data.value.objecttype = form.value.fields.objecttype.choices[0][0];
            }

            const formEl = ref(null);
            const metadata = ref(deepFreeze(templateMetadataCombine(null, data.value.data || [])));

            async function submit(){

                if(mdRef.value.validate()){
                    const form_data = new FormData(formEl.value);
                    const data = exportMetadata(metadata.value)
                    if(data.length == 0){
                        Notify.create({
                            type: "negative",
                            message: "No metadata set",
                        });
                        return;
                    }
                    form_data.append("data", JSON.stringify(data));
                    if(objectType.value){
                        form_data.append("objecttype_set", objectType.value);
                    }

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
                            // response.messages.forEach(msg => {
                            //     Notify.create({
                            //         message: msg.text,
                            //         type: msg.level === "success" ? "positive" : undefined,
                            //     });
                            // });
                        }
                        response.errors = getErrors();
                        emit("submitted", response.data);
                        emit("success", response.data);
                    }
                    else{
                        errors.value = getErrors(response.form.errors);
                    }
                }
            }

            return {
                loading, htmlForm, /*readonly,*/ // cancelUrl,
                submit, fields, data, metadataRefs, formEl, metadata,
            }
        },
    }
</script>

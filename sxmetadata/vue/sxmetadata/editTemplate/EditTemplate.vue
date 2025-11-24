<template>
    <form ref="htmlForm" @submit.prevent="submit" novalidate id="experiment-edit-form" class="sx-form">
        <div class="header bg-white">
            <div class="sx-top">
                <div class="sx-title">
                    <!--img class="icon" :src="icon" alt="" /-->
                    <span v-if="editId">Edit metadata template</span>
                    <span v-else-if="readonly">View metadata template</span>
                    <span v-else>Create new metadata template</span>
                </div>
                <div class="sx-buttons">
                    <q-btn type="a" color="secondary" label="Back" :href="cancelUrl" :disable="loading"></q-btn>
                    <q-btn color="primary" type="submit" label="Save" :loading="loading"></q-btn>
                </div>
            </div>
        </div>

        <q-card-section class="sx-form q-pb-xs">
            <div class="d-grid grid-md-col-4 grid-gap-05 q-px-md q-pt-md bg-grey-3">
                <q-input dense class="grid-md-col-span-1" v-bind="fields.name" :error="Boolean(nameErr)" :error-message="nameErr" :readonly="readonly"></q-input>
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
                <div class="flex justify-end items-start">
                    <q-btn class="q-pa-none" color="primary">
                        <q-toggle class="fs-08 q-pr-md" color="sx-green" v-bind="fields.public" :disable="readonly"></q-toggle>
                    </q-btn>
                </div>
            </div>
            <metadata-description style="border-top: solid #d2d2d2 1px;" :edit_template="true" :edit="true" :init-data="data.data" ref="mdRef" template></metadata-description>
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
    #experiment-edit-form .field-required .q-field__label::after{
        content: "*";
        color: var(--q-negative);
        padding-left: 0.25rem;
    }
</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, defineAsyncComponent, watch, inject} from "vue";
    import Draggable from "vuedraggable";
    import {QInput, QSelect, Cookies} from "quasar";

    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import OntologySelect from "@screenx/ontology/components/OntologySelect";
    import BrowseComponent from "@screenx/core/components/BrowseComponent";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RemoveForm from "@screenx/core/components/forms/RemoveForm";
    import {urls} from "@screenx/core/utils";
    import MetadataDescription from "../components/MetadataDescription.vue";
    import initData from "../../../../screenx/vue/screenx/initData";
    import {form as frm, formsetValues, DjangoFormSet} from "@maddogcz/djangoforms";

    export default {
        methods: {initData},
        components: {
            DjangoFormSet, Draggable, RemoveForm, BrowseComponent,
            OntologySelect, DialogHeader,
            ModelAutocomplete, QInput, QSelect,
            MetadataDescription,
        },
        name: "EditTemplate",
        emits: ["submitted"],
        props: {
            objectId: {
                type: Number,
                default: null,
            },
            cfg: Object,
            form: Object,
            noSuccessMessage: {
                type: Boolean,
                default: false,
            },
            template: Object,
            initData: Object,
        },
        setup(props, {emit}){
            const {objectId} = toRefs(props);
            const metadataRefs = ref({});

            const htmlForm = ref(null);
            const mdRef = ref(null);
            const loading = ref(false);
            const cancelUrl = ref("");
            const selectedGroups = ref([]);
            const nameErr = ref("");
            const initObj = ref(null);
            const editId = computed(() => objectId.value);
            const readonly = ref(false);
            const user = inject("user");

            const {
                form
            } = toRefs(props);
            const {fieldsCfg, errors, data, fieldType, cfg: fcfg} = frm(form);
            const fields = fieldsCfg();

            async function submit(){
                if(!data.value.name.trim()){
                    nameErr.value = "This field is required"
                }
                else{
                    nameErr.value = "";
                }
                if(mdRef.value.validate()){
                    const form_data = new FormData();
                    form_data.append("data", JSON.stringify(mdRef.value.save()));
                    form_data.append("name", data.value.name);
                    form_data.append("objecttype", data.value.objecttype);
                    form_data.append("public", data.value.public);
                    form_data.append("user_groups", data.value.user_groups);
                    form_data.append("user", user.pk);

                    if(!nameErr.value){
                        const u = await (objectId.value ? urls("templates:edit", [objectId.value]): urls("templates:add", null));
                        await axios.post(
                            u, form_data, {
                                headers: {
                                    "X-CSRFToken": Cookies.get("csrftoken"),
                                }
                            }
                        );
                    }
                }
            }

            return {
                loading, htmlForm, cancelUrl, readonly, nameErr, selectedGroups, editId, submit, mdRef, fields, data, user, metadataRefs
            }
        },
    }
</script>
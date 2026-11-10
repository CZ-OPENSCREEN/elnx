<template>
    <q-dialog v-model="showConfirmOverwrite" persistent>
    <q-card>
        <q-card-section>
            <div class="row items-start justify-between">
                <div class="text-h6">Previous Zenodo publications:</div>
                <q-btn dense flat icon="sym_o_close" class="q-ml-md" @click="$emit('close')" />
            </div>
            <div class="text-subtitle2 q-mt-sm">
                <ul>
                <li v-for="upload in previousUploads" :key="upload.id">
                    <span class="q-chip q-ma-xs" :class="upload.draft ? 'bg-thirdary' : 'bg-positive'" style="padding: 2px 6px; font-size: 0.85em;" dense small>{{ upload.draft ? 'Draft' : 'Published' }}</span>
                    <a :href="upload.url" target="_blank" style="font-size: 1.1em;">{{ upload.title || 'Untitled' }}</a>
                    
                    <span class="text-grey" style="font-size: 0.85em;"> by {{ upload.user }}, </span>
                    <span class="text-grey" style="padding-right: 50px; font-size: 0.85em;"> {{ new Date(upload.created).toLocaleString() }}</span>
                </li>
                </ul>
                Do you want to publish again?
            </div>
        </q-card-section>

        <q-card-actions align="right">
        <q-btn flat label="Cancel" color="primary" @click="$emit('close')" />
        <q-btn flat label="Publish Again" color="primary" @click="confirmOverwrite" />
        </q-card-actions>
    </q-card>
    </q-dialog>

    <q-dialog v-model="showZenodoDialog" persistent>
        <q-card style="min-width: 500px; max-width: 90vw">
            <q-card-section>
                <div class="text-h6">Publish to <a href="https://zenodo.org/" target="_blank" class="text-primary">Zenodo</a></div>
                <div class="text-subtitle2 q-mt-sm">Review metadata before publishing:</div>
                <q-btn dense flat icon="sym_o_close" class="absolute-top-right q-mr-sm q-mt-sm" @click="$emit('close')" />
            </q-card-section>

            <q-card-section>
                <q-input v-model="zenodoMetadata.title" label="Title" dense filled class="required-field"/>
                <q-input v-model="zenodoMetadata.description" type="textarea" label="Description" dense filled class="q-mt-sm required-field" />
                <q-select v-model="zenodoMetadata.upload_type" :options="uploadTypeOptions" label="Upload Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                <q-select v-if="zenodoMetadata.upload_type ==='publication'" v-model="zenodoMetadata.extra_metadata.publication_type" :options="publicationTypeOptions" label="Publication Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                <q-select v-if="zenodoMetadata.upload_type ==='image'" v-model="zenodoMetadata.extra_metadata.image_type" :options="imageTypeOptions" label="Image Type" dense filled emit-value map-options class="q-mt-sm required-field" />
                <q-select v-model="zenodoMetadata.access_right" :options="accessRightOptions" label="Access Right" dense filled emit-value map-options class="q-mt-sm required-field" />
                <q-select ref="licenseSelectRef" v-if="zenodoMetadata.access_right ==='open' || zenodoMetadata.access_right === 'embargoed'" v-model="zenodoMetadata.extra_metadata.license" :options="licenseOptions" label="License" dense filled emit-value map-options class="q-mt-sm" @focus="onLicenseSelect" :loading="fetchingLicenses" />
                <q-input v-if="zenodoMetadata.access_right === 'embargoed'" v-model="zenodoMetadata.extra_metadata.embargo_date" type="date" label="Embargo Date" dense filled class="q-mt-sm required-field" :min="(new Date()).toISOString().split('T')[0]" />
                <!-- Access conditions are probably no longer supported, although they are listed in the current Zenodo documentation (https://developers.zenodo.org/#representation) -->
                <!--<q-input v-if="zenodoMetadata.access_right === 'restricted'" v-model="zenodoMetadata.extra_metadata.access_conditions" type="textarea" label="Access Conditions" dense filled class="q-mt-sm" />-->
                <q-btn size="sm" flat dense color="primary" :label="showAdvancedMetadata ? 'Less' : 'More'" :icon="showAdvancedMetadata ? 'sym_o_arrow_drop_up' : 'sym_o_arrow_drop_down'" @click="onExtraMetadata" class="q-mt-sm" />
                <div v-show="showAdvancedMetadata" class="q-mt-md">
                    <div v-for="field in extraMetadataFields" :key="field.value">
                        <q-input v-if="field.value !== 'keywords'"
                            v-model="zenodoMetadata.extra_metadata[field.value]"
                            :label="field.label"
                            dense filled
                            class="q-mt-sm"
                        >
                            <q-tooltip>
                                {{field.description}}
                            </q-tooltip>
                        </q-input>
                        <q-select v-else
                            v-model="zenodoMetadata.extra_metadata[field.value]"
                            :label="field.label"
                            dense filled
                            class="q-mt-sm"
                            multiple use-chips
                            fill-input use-input
                            hint="Confirm by pressing ENTER"
                            @new-value="(val, done) => {
                                if (val && !zenodoMetadata.extra_metadata[field.value].includes(val)) {
                                    done(val)
                                } else {
                                    done()
                                }
                            }"
                        >
                            <template #selected-item="scope">
                                <slot name="selected-item" :scope="scope">
                                    <q-chip removable dense @remove="scope.removeAtIndex(scope.index)" >
                                        {{scope.opt}}
                                    </q-chip>
                                </slot>
                            </template>
                        </q-select>
                    </div>
                </div>
                <q-separator spaced />
                <div class="text-subtitle1 q-mt-md">Creators</div>
                <div class="row q-col-gutter-sm q-mb-md">
                    <q-chip v-for="(creator, index) in zenodoMetadata.creators" 
                        :key="index"
                        outline
                        clickable
                        :color="selectedCreatorIndex === index ? 'primary' : 'grey-5'"
                        text-color="black"
                        @click="toggleSlectedCreator(index)"
                        removable
                        removable-icon="close"
                        @remove="removeCreator(index)"
                    >
                        {{ creator.name }}
                    </q-chip>
                    <q-btn dense flat round color="secondary" icon='sym_o_add' @click="addCreator" />
                </div>
                <div v-if="selectedCreatorIndex !== null" class="q-pa-sm bg-grey-2 rounded-borders">
                    <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].name" label="Name (Last Name, First Name)" dense filled class="required-field" />
                    <q-select
                        v-model="zenodoMetadata.creators[selectedCreatorIndex].affiliation"
                        :options="zenodoMetadata.creators[selectedCreatorIndex].organizations"
                        label="Affiliation"
                        dense filled
                        class="q-mt-sm"
                        clearable
                        use-input
                        new-value-mode="add"
                        @new-value="val => {
                            if (val && !zenodoMetadata.creators[selectedCreatorIndex].organizations.includes(val)) {
                                zenodoMetadata.creators[selectedCreatorIndex].organizations.push(val)
                            }
                        }"
                    >
                        <q-tooltip>
                            Select an affiliation from the dropdown, or type a new one.
                        </q-tooltip>
                    </q-select>
                    <q-input
                        :model-value="zenodoMetadata.creators[selectedCreatorIndex].orcid"
                        @update:model-value="val => {
                            const c = zenodoMetadata.creators[selectedCreatorIndex];
                            c.orcid = val;
                            c.validated_orcid = false;
                        }"
                        label="ORCID"
                        dense filled
                        class="q-mt-sm"
                        mask="####-####-####-###X"
                    >
                        <q-tooltip>
                            If ORCID provided, it must be valid (e.g., 0000-0002-1825-0097)
                        </q-tooltip>
                    </q-input>
                    <!-- <q-input v-model="zenodoMetadata.creators[selectedCreatorIndex].gnd" label="GND" dense filled class="q-mt-sm">
                        <q-tooltip>
                            If GND provided, it must be valid (e.g., 4079154-3)
                        </q-tooltip>
                    </q-input> -->
                </div>
            </q-card-section>

            <q-inner-loading :showing="isPublishing">
                <q-spinner size="50px" color="primary" />
            </q-inner-loading>

            <q-card-actions class="justify-between items-center q-mt-lg q-pt-md">
                <div class="column items-center q-gutter-none">
                    <div class="text-grey-6 text-caption q-mb-none">
                        Environment:
                    </div>
                    <q-select
                        v-model="zenodoMetadata.extra_metadata.sandbox"
                        :options="[
                            { label: 'Official', value: false },
                            { label: 'Sandbox', value: true }
                        ]"
                        dense
                        filled
                        item-aligned
                        emit-value
                        map-options
                        class="env-select"
                    >
                        <q-tooltip>
                            Zenodo environment controls where the record will be published.
                            SANDBOX for testing. OFFICIAL Zenodo for public, permanent records with a DOI.
                        </q-tooltip>
                    </q-select>
                </div>
                <div>
                    <q-btn flat label="Cancel" color="primary" @click="$emit('close')" />
                    <q-btn flat label="Draft" color="primary" @click="() => publishToZenodo(true)"/>
                    <q-btn flat label="Publish" color="primary" :disable="!hasFiles" @click="confirmOrPublish"/>
                </div>
            </q-card-actions>
        </q-card>
    </q-dialog>

    <q-dialog v-model="showPublishConfirm" persistent>
        <q-card>
            <q-card-section class="q-pt-none">
            <div class="text-h6">Are you sure?</div>
            <div class="text-subtitle2 q-mt-sm">Published records cannot be deleted from Zenodo.</div>
            </q-card-section>

            <q-card-actions align="right">
            <q-btn flat label="Cancel" color="primary" @click="$emit('close')" />
            <q-btn flat label="Publish" color="primary" @click="confirmPublish" />
            </q-card-actions>
        </q-card>
    </q-dialog>
</template>

<style scoped>
    .required-field >>> .q-field__label::after {
        content: ' *';
        color: red;
    }

    .env-select {
        font-size: 11px;
        min-height: 18px;
        padding: 0px;
    }
</style>

<script>
    import {ref, toRefs, computed, reactive, nextTick, onMounted} from "vue";
    import { Notify, Cookies } from 'quasar';
    import axios from "axios";
    import { urls } from "@screenx/core/utils.js";

    export default {
        name: "ZenodoExport",
        props: {
            rec: Object,
        },
        emits: ["close"],
        setup(props, {emit}){
            const { rec } = toRefs(props);

            const showZenodoDialog = ref(false);
            const showConfirmOverwrite = ref(false);
            const previousUploads = ref([]);

            const uploadTypeOptions = ref([]);
            const accessRightOptions = ref([]);
            const publicationTypeOptions = ref([]);
            const imageTypeOptions = ref([]);
            const showAdvancedMetadata = ref(false);

            const selectedCreatorIndex = ref(null);

            const hasFiles = computed(() => rec.value.latest.files && rec.value.latest.files.length > 0);

            onMounted(() => {
                checkZenodoUpload();
            });

            async function checkZenodoUpload() {
                try {
                    const response = await axios.get(
                        await urls('notebook:get-zenodo-upload', [rec.value.id])
                    );
                    previousUploads.value = response.data || [];
                } catch (error) {
                    console.error("Failed to check previous Zenodo upload:", error);
                    previousUploads.value = [];
                }

                if (previousUploads.value.length > 0) {
                    showConfirmOverwrite.value = true;
                } else {
                    startZenodoUpload();
                }
            }

            function confirmOverwrite() {
                showConfirmOverwrite.value = false;
                startZenodoUpload();
            }
            
            async function startZenodoUpload() {
                selectedCreatorIndex.value = null;
                const response = await axios.post(
                    await urls('notebook:start-zenodo-upload', [rec.value.latest.id]), {}, {
                        headers: {
                            "X-CSRFToken": Cookies.get("csrftoken"),
                        }
                });

                Object.assign(zenodoMetadata, response.data.upload);

                // initialize
                zenodoMetadata.extra_metadata.keywords = [];
                zenodoMetadata.extra_metadata.sandbox = true;

                await fetchZenodoChoices('upload_type', uploadTypeOptions );
                await fetchZenodoChoices('access_right', accessRightOptions );
                await fetchZenodoChoices('publication_type', publicationTypeOptions );
                await fetchZenodoChoices('image_type', imageTypeOptions );

                showZenodoDialog.value = true;
            }

            async function fetchZenodoChoices(fieldName, choices) {
                const response = await axios.get(`/notebook/zenodo-choices/${fieldName}`);
                choices.value = response.data[fieldName];
            }

            const licenseOptions = ref([]);
            const fetchingLicenses = ref(false);
            const licenseSelectRef = ref(null);

            // fetching licenses only when requested, because they load slow
            async function onLicenseSelect() {
                if (licenseOptions.value.length === 0) {
                    fetchingLicenses.value = true;
                    await fetchZenodoLicenses(licenseOptions);
                    fetchingLicenses.value = false;

                    nextTick(() => {
                        licenseSelectRef.value.showPopup();
                    })
                }
            }

            // parallel approach to make the fetching faster
            async function fetchZenodoLicenses(choices) {
                const licensesUrl = 'https://zenodo.org/api/vocabularies/licenses';
                try {
                    const size = 100; // max per page
                    // get first page to find total licenses count
                    const firstResponse = await axios.get(licensesUrl, {params: { page: 1, size, sort: 'title' }});
                    const total = firstResponse.data.hits.total;
                    const totalPages = Math.ceil(total / size);
                    const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

                    // requests in parallel
                    const requests = pages.map(page =>
                    axios.get(licensesUrl, {
                        params: { page, size, sort: 'title' }
                    }));

                    const responses = await Promise.all(requests);
                    const allLicenses = responses.flatMap(res => res.data.hits.hits);

                    choices.value = allLicenses.map(lic => ({
                    label: lic.title?.en || lic.id,
                    value: lic.id
                    }));
                } catch (error) {
                    console.error("Failed to load licenses:", error);
                    choices.value = [];
                }
            }

            function toggleSlectedCreator(index) {
                if (selectedCreatorIndex === null || selectedCreatorIndex.value !== index) {
                    selectedCreatorIndex.value = index;
                } else {
                    selectedCreatorIndex.value = null;
                }
            }

            function addCreator() {
                zenodoMetadata.creators.push({ name: '', organizations: [], affiliation: '', orcid: '', gnd: '' });
                selectedCreatorIndex.value = zenodoMetadata.creators.length - 1;
            }

            function removeCreator(index) {
                zenodoMetadata.creators.splice(index, 1);
                if (selectedCreatorIndex.value === index) {
                    selectedCreatorIndex.value = null;
                } else if (selectedCreatorIndex.value > index) {
                    selectedCreatorIndex.value--;
                }
            }

            const extraMetadataFields = ref([]);

            async function onExtraMetadata() {
                showAdvancedMetadata.value = !showAdvancedMetadata.value;
                const response = await axios.get('/notebook/zenodo-extra-metadata');
                extraMetadataFields.value = response.data.fields;
            }

            const showPublishConfirm = ref(false);

            function confirmOrPublish() {
                if (!zenodoMetadata.extra_metadata.sandbox) {
                    showPublishConfirm.value = true;
                } else {
                    publishToZenodo(false);
                }
            }

            function confirmPublish() {
                showPublishConfirm.value = false;
                publishToZenodo(false);
            }

            // "reactive" can dynamically add properties
            const zenodoMetadata = reactive({
                id: null,
                title: '',
                description: '',
                upload_type: '',
                access_right: '',
                creators: [],
                draft: false,
                extra_metadata: {},
            });

            const isPublishing = ref(false);

            function addELNXnote() {
                zenodoMetadata.extra_metadata.notes = "This deposit was published via the ELNX software."
            }

            async function publishToZenodo(draft) {
                addELNXnote()
                isPublishing.value = true;
                zenodoMetadata.draft = draft;
                try {
                    const response = await axios.post(
                        await urls('notebook:publish-to-zenodo', [zenodoMetadata.id]),
                        {
                            ...zenodoMetadata,
                        },
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                );

                const success_message = draft 
                    ? `Draft saved to ${response.data.url ? `<a href="${response.data.url}" target="_blank">Zenodo</a>` : ""}`
                    : `Record published to ${response.data.url ? `<a href="${response.data.url}" target="_blank">Zenodo</a>` : ""}`;

                Notify.create({
                    message: success_message,
                    html: true,
                    type: "positive", 
                    timeout: 0,
                    icon: null,
                    actions: [
                        { icon: 'sym_o_close', color: 'white', round: true, handler: () => {} }
                    ]
                });

                showZenodoDialog.value = false;
                emit('close')

                } catch (error) {
                    let error_message = "Failed to proceed";

                    if (error.response && error.response.data && error.response.data.message) {
                        error_message += `: ${error.response.data.message}`;
                    }
                    Notify.create({
                        message: error_message,
                        type: "negative"
                    })
                } finally {
                    isPublishing.value = false;
                }
            }
            
            return {
                publishToZenodo, isPublishing, showZenodoDialog, hasFiles, zenodoMetadata, startZenodoUpload, uploadTypeOptions, 
                accessRightOptions, publicationTypeOptions, imageTypeOptions, licenseOptions, 
                fetchZenodoChoices, fetchZenodoLicenses, onLicenseSelect, fetchingLicenses, licenseSelectRef,
                confirmPublish, showPublishConfirm, selectedCreatorIndex, toggleSlectedCreator, addCreator, removeCreator, 
                onExtraMetadata, showAdvancedMetadata, extraMetadataFields, 
                showConfirmOverwrite, previousUploads, checkZenodoUpload, confirmOverwrite, confirmOrPublish
            }

        }
    }
</script>

<template>
    <div class="q-px-sm">
        <div class="flex items-center justify-between sx-form q-pa-sm">
            <div class="flex items-center">
                <q-btn label="New template" color="primary" icon="fa fa-plus-circle" class="fs-08" disable>
                    <q-badge floating rounded color="red" v-if="newConcept"></q-badge>
                    <q-tooltip>
                        Only privileged users can create Metadata Templates in the <i class="far fa-clipboard-list q-ml-xs"></i> <b>Metadata Template module</b>
                    </q-tooltip>
                </q-btn>
                <q-btn v-bind="sortBtn('name', 'alpha')">
                    <q-tooltip>Sort by name</q-tooltip>
                </q-btn>
                <q-btn v-bind="sortBtn('created', 'numeric')">
                    <q-tooltip>Sort by date created</q-tooltip>
                </q-btn>
            </div>
            <q-input placeholder="Search" :model-value="filter" dense @update:model-value="updateFilter" clearable>
                <template #append>
                    <q-icon name="fa fa-search"></q-icon>
                </template>
            </q-input>
        </div>
        <q-list
            separator dense style="border-top: dashed #d2d2d2 1px;" class="q-pt-sm"
        >
            <template v-if="templates.length">
                <q-item
                    v-for="{pk, name, color, access, icon} in templates"
                    class="bg-sx-light-gray" style="padding: 0.5rem 0.75rem"
                >
                    <q-item-section class="flex grid-gap-025">
                        <q-item-label class="fw-600 fs-08">{{name}}</q-item-label>
                        <q-chip size="xs" text-color="white" class="q-ma-none" :color="color" :icon="`fa fa-${icon}`" style="width: fit-content;">{{access}}</q-chip>
                    </q-item-section>
                    <q-item-section side>
                        <div class="flex grid-gap-025">
                            <q-btn v-bind="buttonAttrs" icon="far fa-eye" color="sx-blue" @click="show(pk)">
                                <q-tooltip>Show template</q-tooltip>
                            </q-btn>
                            <q-btn
                                v-if="useButton" v-bind="buttonAttrs" color="sx-dark-green" icon="fa fa-check" class="q-ml-sm"
                                @click="useTemplate(pk)"
                            >
                                <q-tooltip>Use template</q-tooltip>
                            </q-btn>
                        </div>
                    </q-item-section>
                </q-item>
            </template>
            <q-item v-else>
                <q-item-section avatar>
                    <q-icon name="fa fa-info-circle" color="info"></q-icon>
                </q-item-section>
                <q-item-section>
                    No templates yet
                </q-item-section>
            </q-item>
        </q-list>
        <q-dialog v-model="dialog" full-width full-height persistent>
            <q-card>
                <dialog-header class="dialog-header-dark">
                    <span v-if="editId">Edit template {{initObj.name}}</span>
                    <span v-else-if="readonly">View template</span>
                </dialog-header>
                <q-card-section class="sx-form q-pb-xs">
                    <div class="q-px-md q-pt-md bg-grey-3">
                        <div class="metadata-subtitle">Template Details</div>
                        <div class="d-grid grid-md-col-2 grid-gap-05">
                            <q-input dense class="grid-md-col-span-1" :error="Boolean(nameErr)" :error-message="nameErr" label="Name" v-model="name" :readonly="readonly"></q-input>
                            <div class="flex justify-end items-start">
                                <q-btn class="q-pa-none" color="primary">
                                    <q-toggle name="public" label="Public" class="fs-08 q-pr-md" color="sx-green" v-model="pub" :disable="readonly"></q-toggle>
                                </q-btn>
                            </div>
                        </div>
                    </div>
                    <div class="q-px-md q-pt-md">
                        <div class="metadata-subtitle">Metadata Fields</div>
                        <metadata-description style="border-top: solid #d2d2d2 1px;" :readonly="readonly" :init-data="initObj?.data" ref="mdRef" template :add_field="false"></metadata-description>
                    </div>
                </q-card-section>
                
                <q-card-actions align="right" v-if="!readonly" style="border-top: solid #d2d2d2 1px" class="q-mx-md q-px-none">
                    <q-btn label="Save" icon="fas fa-save" color="sx-dark-green" @click="submit"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<style scoped>

    .groups{
        min-width: 300px;
    }

</style>

<script>
    import axios from "axios";
    import {ref, inject, computed} from "vue";
    import {Cookies, debounce} from "quasar";
    
    import {urls, keySort} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";

    import MetadataDescription from "./MetadataDescription";
    
    export default {
        components: {DialogHeader, MetadataDescription},
        emits: ["useTemplate"],
        props: {
            useButton: {
                type: Boolean,
                default: false,
            },
        },
        setup(props, {emit}){
            const RECORD_OBJECT_TYPE_ID = 128;

            const _templates = ref([]);
            const user = inject("user");
            const userGroups = user.groups;
            const dialog = ref(false);
            const mdRef = ref(null);
            const name = ref("");
            const pub = ref(false);
            const selectedGroups = ref([]);
            const nameErr = ref("");
            const initObj = ref(null);
            const editId = ref(null);
            const filter = ref("");
            const filterVal = ref("");
            const readonly = ref(false);
            const editable = ref(false);

            async function getTemplates() {
                // TODO: is this api call ok?
                const response = await axios.get("/api/templates/", {
                    params: {
                        objecttype: RECORD_OBJECT_TYPE_ID
                    }
                });
                _templates.value = response.data.results;
            }

            getTemplates();
            
            const updateFilterVal = debounce(function(){
                filterVal.value = filter.value;
            });

            function sortVal(t){
                switch(sort.value){
                    case "name":
                        return t.name.label;
                    case "created":
                        return t.created;
                }
            }

            const templates = computed(function(){
                const res = [];
                const fvl = (filterVal.value || "").toLowerCase();
                for(const t of _templates.value){
                    if(!filterVal.value || t.name.toLowerCase().includes(fvl)){
                        const tc = {...t};
                        if(tc.public){
                            tc.icon = "lock-open";
                            tc.color = "sx-dark-green";
                            tc.access = "public";
                        }
                        /*else if(tc.user_groups.length){
                            tc.icon = "lock";
                            tc.color = "info";
                            tc.access = "group";
                        }*/
                        else{
                            tc.icon = "user-lock";
                            tc.color = "negative";
                            tc.access = "private";
                        }
                        res.push(tc);
                    }
                }
                res.sort(keySort(t=>sortVal(t)));
                if(sortDesc.value){
                    res.reverse()
                }
                return res;                
            });

            function updateFilter(val){
                filter.value = val;
                updateFilterVal();
            }

            async function submit(){
                if(!name.value.trim()){
                    nameErr.value = "This field is required"
                }
                else{
                    nameErr.value = "";
                }
                if(mdRef.value.validate()){
                    const data = {
                        data: mdRef.value.save(),
                        name: name.value,
                        public: pub.value,
                        usergroups: selectedGroups.value.map(u=>u.id),
                    };
                    if(!nameErr.value){
                        await axios[editId.value ? "put" : "post"](
                            await urls("notebook:metadata-template", editId.value ? [editId.value]: null), data, {
                                headers: {
                                    "X-CSRFToken": Cookies.get("csrftoken"),
                                }
                            }
                        );
                        dialog.value = false;
                        getTemplates();
                    }
                }
            }

            const buttonAttrs = {
                dense: true, padding: "0.25rem 0.5rem", size:"sm"
            }

            async function getTemplate(pk) {
                return (await axios.get(`/api/templates/${pk}/`)).data;
            }

            function openDialog(){
                if(initObj.value && (editId.value || readonly.value)){
                    name.value = initObj.value.name;
                    const ugs = new Set(initObj.value.user_groups);
                    selectedGroups.value = userGroups.filter(ug=>ugs.has(ug.id));
                    pub.value = initObj.value.public;
                }
                else{
                    name.value = "";
                    selectedGroups.value = [];
                    pub.value = false;
                }
                dialog.value = true;
            }

            async function show(pk){
                editId.value = null;
                initObj.value = await getTemplate(pk);
                readonly.value = true;
                openDialog();
            }

            async function useTemplate(pk){
                const template = await getTemplate(pk);
                emit('useTemplate', template.data);
            }

            const sort = ref("name");
            const sortDesc = ref(false);
            function sortBtn(name, icon){
                const active = name == sort.value;
                return {
                    color: active ? "accent" : "secondary",
                    icon: `fa fa-sort-${icon}-${active && sortDesc.value ? 'up' : 'down'}`,
                    onClick(){
                        if(name == sort.value){
                            sortDesc.value = !sortDesc.value;
                        }
                        else{
                            sort.value = name;
                            sortDesc.value = false;
                        }
                    },
                    flat: true
                }
            }

            return {
                templates, dialog, mdRef, name, submit, pub, userGroups, selectedGroups, nameErr, currentUser: user,
                buttonAttrs, initObj, filter, updateFilter, show, readonly, editable,
                editId, useTemplate, sortBtn
            }
        }
    }
</script>
<template>
    <div class="q-px-sm">
        <div class="flex items-center justify-between sx-form q-pa-sm">
            <div class="flex items-center">
                <!-- <q-btn label="New template" color="primary" icon="sym_o_add_circle" class="fs-08" type="a" :href="purls.add_template"> -->
                    <q-btn label="New template" color="primary" icon="sym_o_add_circle" class="fs-08" type="a" @click="openTemplateDialog()">
                    <!--q-badge floating rounded color="red" v-if="newConcept"></q-badge-->
                    <!--q-tooltip>
                        Only privileged users can create Metadata Templates in the <q-icon name="sym_o_assignment" class="q-ml-xs" /> <b>Metadata Template module</b>
                    </q-tooltip-->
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
                    <q-icon name="sym_o_search"></q-icon>
                </template>
            </q-input>
        </div>
        <q-list
            separator dense style="border-top: dashed #d2d2d2 1px;" class="q-pt-sm"
        >
            <template v-if="templates.length">
                <q-item
                    v-for="{pk, name, color, access, icon, user_id} in templates"
                    class="bg-sx-light-gray" style="padding: 0.5rem 0.75rem"
                >
                    <q-item-section class="flex grid-gap-025">
                        <q-item-label class="fw-600 fs-08">{{name}}</q-item-label>
                        <q-chip size="xs" text-color="white" class="q-ma-none" :color="color" :icon="qicon(icon)" style="width: fit-content;">{{access}}</q-chip>
                    </q-item-section>
                    <q-item-section side>
                        <div class="flex grid-gap-025">
                            <q-btn v-if="showButton" v-bind="buttonAttrs" icon="sym_o_visibility" color="sx-blue" @click="openTemplateDialog(pk, true)">
                                <q-tooltip>Show template</q-tooltip>
                            </q-btn>
                            <!-- TODO: template edit security : now can edit only creator. Add maybe suiperuser, group head? Also do same thing on backend -->
                            <q-btn @click="openTemplateDialog(pk)" v-if="user_id == currentUser.pk" icon="sym_o_edit_square" color="warning" dense>
                                <q-tooltip>Edit template</q-tooltip>
                            </q-btn>
                            <q-btn @click="openTemplateDialog(pk, false, true)" icon="sym_o_copy_all" color="warning" dense>
                                <q-tooltip>Clone template</q-tooltip>
                            </q-btn>
                            <q-btn
                                v-if="useButton" v-bind="buttonAttrs" color="sx-dark-green" icon="sym_o_check" class="q-ml-sm"
                                aria-label="Use template" @click="useTemplate(pk)"
                            >
                                <q-tooltip>Use template</q-tooltip>
                            </q-btn>
                        </div>
                    </q-item-section>
                </q-item>
            </template>
            <q-item v-else>
                <q-item-section avatar>
                    <q-icon name="sym_o_info" color="info"></q-icon>
                </q-item-section>
                <q-item-section>
                    No templates yet
                </q-item-section>
            </q-item>
        </q-list>

        <q-dialog :model-value="templateData !== null" @hide="templateData=null" full-height full-width persistent>
            <q-card>
                <dialog-header>
                    <span v-if="readonly">View template</span>
                    <span v-else-if="templateData.objectId">Edit template</span>
                    <span v-else>Add metadata template</span>
                </dialog-header>
                <edit-template :readonly="readonly" @submitted="templateAdded" no-success-message v-bind="templateData"></edit-template>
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
    import {ref, inject, computed, toRefs} from "vue";
    import {Cookies, debounce} from "quasar";
    
    import {urls, keySort, qicon, deepFreeze} from "@screenx/core/utils.js";
    import initData from "@screenx/core/initData.js";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";

    import MetadataBlock from "./MetadataBlock.vue";
    import EditTemplate from "../editTemplate/EditTemplate.vue";
    
    export default {
        components: {DialogHeader, MetadataBlock, EditTemplate},
        emits: ["useTemplate"],
        props: {
            useButton: {
                type: Boolean,
                default: false,
            },
            showButton: {
                type: Boolean,
                default: false,
            },
            objectType: String,
        },
        setup(props, {emit}){
            // const RECORD_VER_OBJECT_TYPE_ID = 130;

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
            const purls = ref({});

            const {objectType} = toRefs(props);

            async function getTemplates() {
                const params = {};
                if(objectType.value){
                    params["objecttype_name"] = objectType.value;
                }
                const response = await axios.get(purls.value.template_api, {
                    params
                });
                _templates.value = deepFreeze(response.data.results);
            }

            const prm = urls(
                ["templates:add", "api:MetadataTemplate-list", ["api:MetadataTemplate-detail", ["0000"]]]
            ).then(([at, api, td])=>{
                purls.value = {
                    add_template: at,
                    template_api: api,
                    template_detail: td,
                };

            });

            prm.then(()=>getTemplates());

            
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
                    if(t.name.toLowerCase().includes(fvl)){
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
                return deepFreeze(res);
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
                return (await axios.get(purls.value.template_detail.replace("0000", pk))).data;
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
                emit('useTemplate', template);
            }

            const sort = ref("name");
            const sortDesc = ref(false);
            function sortBtn(name, icon){
                const active = name == sort.value;
                return {
                    color: active ? "accent" : "secondary",
                    icon: `mdi-sort-${icon === 'alpha' ? 'alphabetical' : 'numeric'}-${active && sortDesc.value ? 'descending' : 'ascending'}`,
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

            const templateData = ref(null);
            async function openTemplateDialog(id=null, ro=false, clone=false){
                const attrs = {};
                if(objectType.value){
                    attrs.objecttype_set = objectType.value;
                }
                if(id){
                    const res = await initData(await urls("templates:edit", [id]), attrs);
                    if(clone){
                        res.objectId = null;
                        res.form.data.name = "";
                    }
                    templateData.value = deepFreeze(res);
                }
                else{
                    templateData.value = deepFreeze(await initData(await urls("templates:add"), attrs));
                }
                readonly.value = ro
                // templateDialog.value = true;
            }

            function templateAdded(val){
                getTemplates();
                templateData.value = null;
            }

            return {
                templates, dialog, mdRef, name, submit, pub, userGroups, selectedGroups, nameErr, currentUser: user,
                buttonAttrs, initObj, filter, updateFilter, show, readonly, editable,
                editId, useTemplate, sortBtn, purls, templateData, openTemplateDialog, templateAdded, qicon
            }
        }
    }
</script>

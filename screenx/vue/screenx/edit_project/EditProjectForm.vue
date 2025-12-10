<template>
    <form ref="htmlForm" class="sx-form" @submit.prevent="formSubmit" novalidate>
        <div class="sx-container q-my-lg">
            <div
                class="flex items-center justify-between q-pa-sm bg-sx-black text-sx-white grid-gap-05"
                :style="{position: 'sticky', top: `${headerTop}px`, 'z-index': 10,}"
            >
                <div class="q-ml-sm sx-title fs-1">
                    <img class="icon invert" :src="icon" alt="" />
                    <span v-if="objectId">Edit {{data.name}}</span>
                    <span v-else>Create project {{ siteTitle == 'ELNX' ? 'notebook' : ''}}</span>
                </div>
                
                <div class="sx-buttons">
                    <q-btn color="sx-red" @click="$emit('cancel')">
                        <i class="fs-15 fas fa-times-circle"></i>
                        <span class="q-ml-sm fs-08 gt-sm">Cancel</span>
                        <q-tooltip>
                            Cancel
                        </q-tooltip>
                    </q-btn>
                    <q-btn color="sx-dark-green" type="submit" :loading="loading">
                        <i class="fs-15 fas fa-check-circle"></i>
                        <span class="q-ml-sm fs-08 gt-sm">Save</span>
                        <q-tooltip>Save</q-tooltip>
                    </q-btn>
                </div>
            </div>
            
            <div class="sx-form-section q-mt-sm">
                <div class="d-grid grid-md-col-2 grid-gap-15">
                    <q-input v-bind="fields.name" class="col"></q-input>
                    <q-input v-bind="fields.short_name" class="col"></q-input>
                    <model-autocomplete
                        v-if="fields.project_parent"
                        v-bind="fields.project_parent" class="col"
                        :prefilter="parentPrefilter"
                    ></model-autocomplete>
                    <model-autocomplete v-if="fields.type" v-bind="fields.type" class="col"></model-autocomplete>
                    <model-autocomplete v-if="fields.financing_model" v-bind="fields.financing_model" class="col"></model-autocomplete>
                    <model-autocomplete v-if="fields.funds" v-bind="fields.funds" class="col"></model-autocomplete>
                    <q-select v-if="fields.access" v-bind="fields.access"></q-select>
                    <model-autocomplete v-if="fields.status" v-bind="fields.status" class="col"></model-autocomplete>
                    <model-autocomplete v-if="fields.user_groups" v-bind="fields.user_groups" :options-sort="usergroupOptionSort">
                        <template #selected-item="scope">
                            <q-chip @remove="scope.removeAtIndex(scope.index)" :tablindex="scope.tabindex" removable
                                :color="scope.opt.value == data.main_group ? 'accent' : null" clickable
                                @click.stop.prevent="data.main_group=scope.opt.value"
                            >
                                {{scope.opt.label}}
                                <q-tooltip>
                                    {{data.main_group == scope.opt.value ? 'Main group' : 'Set as main group'}}
                                </q-tooltip>
                            </q-chip>
                        </template>
                        <template #option="scope">
                            <q-item v-bind="scope.itemProps">
                                <q-item-section>{{scope.opt.label}}</q-item-section>
                                <q-item-section side v-if="ugSet.has(scope.opt.value)">
                                    <q-badge color="accent">My group</q-badge>
                                </q-item-section>
                            </q-item>
                        </template>
                    </model-autocomplete>
                    <input type="hidden" :name="fields.main_group.name" :value="data.main_group">
                    <q-input v-bind="fields.description" class="grid-md-col-span-2"></q-input>
                    <ontology-select v-for="of in ontoFields" v-bind="fields[of]"></ontology-select>
                    <slot name="mainSection"></slot>
                </div>
                <div class="q-mt-md">
                    <attachment-manager model="screenx.Project" :pk="objectId" v-if="objectId" class="q-my-md" />
                    <q-file
                        v-else
                        multiple use-chips label="Attachments" v-model="attachments"
                        name="attachments"
                    >
                        <template #prepend>
                            <q-icon name="fa fa-paperclip"></q-icon>
                        </template>
                    </q-file>
                </div>
            </div>

            <div class="q-mt-lg">
                <div class="sx-top q-mt-sm">
                    <div class="sx-title">
                        <i class="icon far fa-clipboard-list"></i>
                        Metadata Templates
                    </div>
                </div>

                <div class="sx-form-section">
                    <metadata-edit-block v-for="(d, idx) in metadata" :template="d.template" :metadata="d.metadata" :edit="true" :key="idx" :ref="(el) => (metadataRefs[idx] = el)" />
                </div>
            </div>

            <div class="q-mt-lg">
                <div class="sx-top q-mt-sm">
                    <div class="sx-title">
                        <i class="icon far fa-users"></i>
                        Roles
                    </div>
                </div>
                
                <div class="sx-form-section">
                    <django-form-set :errors="rErrors" :form="rolesForm" :data="rData">
                        <template #form="{formCfg, data, index}">
                            <div class="row grid-gap-1 q-mt-md role items-baseline q-pb-md border-bottom full-width">
                                <!-- <q-btn flat round @click="rData.splice(index, 1);rErrors.splice(index, 1);" icon="fa fa-times"></q-btn> -->
                                <remove-form
                                    :data="data" :prefix="formCfg.prefix" :index="index" v-model="data.DELETE"
                                    @delete-form="rData.splice(index, 1);rErrors.splice(index, 1);"
                                ></remove-form>
                                <div class="d-grid grid-md-col-2 grid-gap-1 col">
                                    <q-select v-bind='formCfg.fieldsCfg.role' class="col"/>
                                    <!-- <input type="hidden" :name="`${formCfg.prefix}-id`" :value="data.id">
                                    <input type="hidden" :name="`${formCfg.prefix}-experiment`" :value="data.experiment"> -->
                                    <input v-for="idf in rolesForm.id_fields" :key="idf" v-bind="formCfg.fieldsCfg[idf]">
                                    <model-autocomplete
                                        v-bind='formCfg.fieldsCfg.user' keep-object
                                        :autocomplete-extra="{
                                            'serializer': 'screenx.api.serializers.UserSerializer',
                                            'serializer_params': JSON.stringify({'include': ['groups']}),
                                        }"
                                    >
                                        <template #option="scope">
                                            <q-item v-bind="scope.itemProps">
                                                <q-item-section>
                                                    {{scope.opt.label}}
                                                </q-item-section>
                                                <q-item-section side>
                                                    <div class="q-gutter-xs">
                                                        <q-badge
                                                            v-for="g in scope.opt.object?.groups || []"
                                                            :color="ugSet.has(g.id) ? 'accent' : 'primary'"
                                                        >
                                                            {{g.short_name || g.name}} <span v-if="g.head">*</span>
                                                            <q-tooltip v-if="g.short_name || g.head">{{g.name}} <strong v-if="g.head">HEAD</strong></q-tooltip>
                                                        </q-badge>
                                                    </div>
                                                </q-item-section>
                                            </q-item>
                                        </template>
                                    </model-autocomplete>
                                    <!-- <model-autocomplete v-bind='formCfg.fieldsCfg.organization'/> -->
                                </div>
                            </div>
                        </template>
                    </django-form-set>
                
                    <q-btn icon="fa fa-plus" color="accent" @click="addEmptyRole()" class="q-mt-md">
                        <q-tooltip>Add role</q-tooltip>
                    </q-btn>
                
                </div>
            </div>

            <div class="q-mt-lg">
                <div class="sx-top q-mt-sm">
                    <div class="sx-title">
                        <i class="icon far fa-external-link"></i>
                        External IDs
                    </div>
                </div>
                <div class="sx-form-section">
                    <django-form-set :errors="eErrors" :form="eidForm" :data="eData">
                        <template #form="{formCfg, data, index}">
                            <div class="row grid-gap-1 q-mt-md role items-baseline q-pb-md border-bottom full-width">
                                <!-- <q-btn round flat @click="eData.splice(index, 1);eErrors.splice(index, 1);" icon="fa fa-times"></q-btn> -->
                                <remove-form
                                    :data="data" :prefix="formCfg.prefix" :index="index" v-model="data.DELETE"
                                    @delete-form="eData.splice(index, 1);eErrors.splice(index, 1);"
                                ></remove-form>
                                <div class="d-grid grid-md-col-4 grid-gap-15 col">
                                    <input v-for="idf in eidForm.id_fields" :key="idf" v-bind="formCfg.fieldsCfg[idf]">
                                    <q-input v-for="f in ['eid', 'type', 'url']" :key="f" v-bind="formCfg.fieldsCfg[f]" />
                                    <q-input v-bind="{...formCfg.fieldsCfg.note, type: 'textarea'}" autogrow />
                                </div>
                            </div>
                        </template>
                    </django-form-set>
                    <q-btn icon="fa fa-plus" color="accent" @click="addEmptyEid()" class="q-mt-md">
                        <q-tooltip>Add external ID</q-tooltip>
                    </q-btn>
                </div>
            </div>

        </div>
    </form>
</template>

<style>
    .border-bottom{
        border-bottom: solid var(--sx-gray) 1px;
    }

</style>

<script>
    import {ref, toRefs, onMounted, inject, watch, watchEffect, computed, nextTick} from "vue";
    import axios from "axios";
    import {Dialog} from "quasar";
    import {form as frm, formsetValues, DjangoFormSet} from "@maddogcz/djangoforms";
    
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import RemoveForm from "@screenx/core/components/forms/RemoveForm";
    import AttachmentManager from "@screenx/core/components/AttachmentManager";
    import {editFormSubmit} from "@screenx/core/components/forms/composables";
    import {urls, hasKey, keySort, safeHtml} from "@screenx/core/utils";
    import unloadCheck from "@screenx/core/unload";
    import OntologySelect from "@screenx/ontology/components/OntologySelect";
    import MetadataEditBlock from "@screenx/sxmetadata/components/MetadataEditBlock";

    export default {
        components: {
            DjangoFormSet,
            RemoveForm,
            // Draggable,
            ModelAutocomplete,
            AttachmentManager,
            OntologySelect,
            MetadataEditBlock,
        },
        props: ["form", "rolesForm", "eidForm", "urlCreate", "urlEdit", "objectId", "metadata_templates"],
        emits: ["success", "cancel"],
        setup(props, {emit}) {
            const {form, eidForm, rolesForm, objectId, urlCreate, urlEdit, metadata_templates} = toRefs(props);

            const {fieldsCfg, errors, data, fieldType, cfg} = frm(form);
            if (!data.value.funds) {
                data.value.funds = [];
            }
            const fields = fieldsCfg();

            const metadataRefs = ref({});
            const metadata = computed(() => {
                const metadata = {};
                const listed = [];
                for (const template of metadata_templates.value) {
                    if (template.id in form.value.data.metadata) {
                        metadata[template.id] = {template: template, metadata: form.value.data.metadata[template.id]};
                        listed.push(template.id);
                    } else {
                        metadata[template.id] = {template: template, metadata: {data: []}};
                    }
                }
                /*for (const metadata of mainForm.value.data.metadata.filter()) {

                }*/

                return metadata;
            });

            const mainGroup = computed(()=>data.value.main_group);
            watchEffect(function(){ // sync main group
                if(data.value.user_groups.length == 0){
                    data.value.main_group = null;
                }
                else if(data.value.user_groups.findIndex(ug=>{
                    let val;
                    if(ug.constructor === Object){
                        val = ug.value;
                    }
                    else{
                        val = ug;
                    }
                    return val == data.value.main_group;
                }) < 0){
                    data.value.main_group = data.value.user_groups[0].value;
                }
            });

            watch(mainGroup, async function(val){
                for(const f of Object.keys(fields)){
                    if(f.startsWith("parameter_")){
                        delete form.value.fields[f];
                        delete fields[f];
                    }
                }
                if(!val){
                    return;
                }
                const resp = await axios.get(
                    await urls("projects:onto-fields", [val])
                );


                const nfs = resp.data.fields;
                for(const {name, field} of nfs){
                    form.value.fields[name] = field;
                    fields[name] = cfg.fieldCfg(name);
                    if(!hasKey(data.value, name)){
                        data.value[name] = [];
                        errors.value[name] = [];
                    }
                }

            });

            const ontoFields = computed(function(){
                const res = [];
                for(const fn of Object.keys(fields)){
                    const f = form.value.fields[fn];
                    if(f.widget == "OntologySelect"){
                        res.push(fn);
                    }
                }
                return res;
            });

            const {
                data: eData, errors: eErrors,
                getData: getEData, getErrors: getEErrors
            } = formsetValues(eidForm);

            const {
                data: rData, errors: rErrors,
                getData: getRData, getErrors: getRErrors
            } = formsetValues(rolesForm);

            const addEmptyRole = () => {
                rData.value.push(getRData());
                rErrors.value.push(getRErrors());
            };

            const addEmptyEid = () => {
                eData.value.push(getEData());
                eErrors.value.push(getEErrors());
            };

            const funds = ref([]);
            const htmlForm = ref(null);
            const { register, unregister } = unloadCheck();
            const headerTop = ref(0);
            onMounted(async ()=> {
                register(htmlForm);
                headerTop.value = document.getElementsByTagName("header")[0].offsetHeight;
            });

            let confirmAccess = false;

            function modFd(fd){
                if(confirmAccess){
                    fd.set("confirm_access", "true");
                }
            }

            const {submit, loading} = editFormSubmit(
                objectId, htmlForm, urlCreate, urlEdit, null, errors, null, modFd, metadataRefs
            );

            async function formSubmit(evt){

                const res = await submit(evt);
                if(res.status){
                    if(res.confirm_access){
                        Dialog.create({
                            title: "Confirm submission",
                            message: safeHtml`With current settings you will <strong>lose ${res.confirm_access == 'write' ? 'write permission' : 'complete access'}</strong> to this project. Are you sure you want to continue?`,
                            cancel: true,
                            html: true,
                            persistent: true,

                        }).onOk(function(){
                            confirmAccess = true;
                            formSubmit(evt);
                        });
                    }
                    else{
                        unregister();
                        emit("success", res.url);
                        window.location = res.url;
                    }
                    unregister();
                    emit("success", res.url);
                }
                else{
                    if(res.roles_form && res.roles_form.errors){
                        rErrors.value = res.roles_form.errors;
                    }

                    if(res.eid_form && res.eid_form.errors){
                        eErrors.value = res.eid_form.errors;
                    }
                }
                confirmAccess = false;

            }
            const user = inject("user");
            // const UserGroupPrefilter = ref({user: user.pk});
            // const UserPrefilter = ref({user_groups__in: user.user_groups});
            const siteTitle = window.SITE_TITLE;
            const ugSet = new Set(user.groups.map(u=>u.id));
            const usergroupOptionSort = keySort(function(ug){
                return [ugSet.has(ug.value) ? 0 : 1, ug.label];
            });
            
            return {
                icon: require("@screenx/core/assets/img/icons/project_icon.svg"),

                fields, data, errors, fieldType, htmlForm,

                eErrors, eData, addEmptyEid,

                rErrors, rData, addEmptyRole,
                // cancelUrl,
                formSubmit,
                funds, unregister,
                submit, loading,
                attachments: ref([]),
                // UserGroupPrefilter,
                // UserPrefilter,
                headerTop,
                siteTitle,
                parentPrefilter: {project_parent__isnull: true},
                ontoFields, usergroupOptionSort, ugSet,
                metadata, metadataRefs
            }
        },
    }
</script>

<template>
    <div>
        <div class="flex justify-between sx-form">
            <div class="flex items-center">
                <q-btn label="New template" color="sx-dark-green" icon="sym_o_add_circle" class="fs-08" @click="checkConcept()">
                    <q-badge floating rounded color="red" v-if="newConcept"></q-badge>
                </q-btn>
                <q-btn v-bind="sortBtn('name', 'alpha')">
                    <q-tooltip>Sort by name</q-tooltip>
                </q-btn>
                <q-btn v-bind="sortBtn('created', 'numeric')">
                    <q-tooltip>Sort by date created</q-tooltip>
                </q-btn>
            </div>
            <q-input dense placeholder="Search" :model-value="filter" @update:model-value="updateFilter" clearable>
                <template #append>
                    <q-icon name="sym_o_search"></q-icon>
                </template>
            </q-input>
        </div>
        <q-list v-if="templates.length" separator dense style="border-top: dashed #d2d2d2 1px;" class="q-mt-sm q-pt-sm">
            <q-item v-for="t in templates" class="bg-sx-light-gray" style="padding: 0.5rem 0.75rem">
                <q-item-section class="flex grid-gap-025">
                    <q-item-label class="fw-600 fs-08">
                        {{t.latest.label}}
                    </q-item-label>
                    <q-chip size="xs" text-color="white" class="q-ma-none" :color="t.color" :icon="qicon(t.icon)" style="width: fit-content;">{{t.type}}</q-chip>
                </q-item-section>
                <q-item-section side >
                    <div class="flex grid-gap-025">
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="sym_o_content_copy" @click="copy(t)" color="primary">
                            <q-tooltip>Clone template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="sym_o_edit_square" color="warning" @click="checkConcept(t)" v-if="t.user==user.pk">
                            <q-badge floating rounded color="red" v-if="t.has_concept"></q-badge>
                            <q-tooltip>Edit template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="sym_o_visibility" color="sx-blue" @click="recView=t">
                            <q-tooltip>Show template</q-tooltip>
                        </q-btn>
                        <q-btn dense padding="0.25rem 0.5rem" size="sm" icon="sym_o_delete" color="sx-red" @click="deleteTemplate(t)" v-if="t.user==user.pk">
                            <q-tooltip>Delete template</q-tooltip>
                        </q-btn>
                        <q-btn
                            v-if="useButton" dense padding="0.25rem 0.5rem" size="sm" color="sx-dark-green" icon="sym_o_check" class="q-ml-sm"
                            @click="$emit('useTemplate', t.latest.text)"
                        >
                            <q-tooltip>Use template</q-tooltip>
                        </q-btn>
                    </div>
                </q-item-section>
            </q-item>
        </q-list>
    </div>
    <q-dialog :model-value="recView !== null" @hide="recView=null" full-height full-width>
        <q-card>
            <dialog-header>{{recView.latest.label}}</dialog-header>
            <q-card-section>
                <record-wrapper :rec="recView"></record-wrapper>
            </q-card-section>
        </q-card>
    </q-dialog>
    <q-dialog persistent :model-value="dialog && form !== null" @hide="dialog=false" full-height full-width allow-focus-outside>
        <q-card class="bg-sx-light-gray">
                <!-- :is="RecordForm" -->
            <record-form
                :form="form" template :revision="revision" :defaults="defaults"
                @cancel="closeForm(true)" @added="templateAdded" @revised="closeForm(true)"
                :concept="concept" @update:concept="updateConcept"
                :record-lock-duration="recordLockDuration" :concept-checked="conceptChecked"
            >
                <template #title>
                    <template v-if="revision">Edit</template><template v-else>Create</template> content template
                </template>
            </record-form>
        </q-card>
    </q-dialog>
</template>

<script>
    import {ref, watch, defineAsyncComponent, inject, computed} from "vue";
    import {Dialog, Cookies, Notify, debounce} from "quasar";
    import axios from "axios";
    import {urls, keySort, qicon, deepFreeze} from "@screenx/core/utils.js"
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    // import RecordForm from "./RecordForm.vue";
    import RecordWrapper from "./RecordWrapper.vue";
    import {checkConceptCore} from "../composables/notebook.js";

    // side-steps circular import
    const RecordForm = defineAsyncComponent(()=>import("./RecordForm.vue"));
    export default {
        components: {RecordForm, DialogHeader, RecordWrapper},
        inheritAttrs: false,
        props: {
            useButton: {
                type: Boolean,
                default: false,
            },
            recordLockDuration: Number,
        },
        emits: ["useTemplate"],
        setup(props){
            const form = ref(null);
            const dialog = ref(false);
            const newConcept = ref(false);
            const conceptChecked = ref(null);

            watch(dialog, async function(val){
                if(val && !form.value){
                    form.value = (await axios.get(await urls("notebook:record-form"))).data.form;
                }
            });

            async function getTemplateIds(){
                return (await axios.get(await urls("notebook:get-template-ids"))).data.ids;
            }


            async function getTemplates(){
                const ids = await getTemplateIds();
                const res = (await axios.get(await urls("notebook:get-templates"), {
                    params: {
                        ids
                    }
                })).data.results;
                for(const r of res){
                    let type, icon, color;
                    if(r.latest.public){
                        type = "public";
                        icon = "lock-open";
                        color = "sx-dark-green"
                    }
                    else if(r.latest.user_groups?.length){
                        type = "group";
                        icon = "lock";
                        color = "sx-blue";
                    }
                    else{
                        type = "private";
                        icon = "user-lock";
                        color = "sx-red";
                    }
                    r.type = type;
                    r.icon = icon;
                    r.color = color;
                }
                _templates.value = deepFreeze(res);

            }
            const _templates = ref([])
            const revision = ref(null);
            const defaults = ref({});
            const concept = ref(null);
            getTemplates();

            const recView = ref(null);

            async function _copy(rec){
                await checkConcept(rec, false);
                revision.value = null;
                defaults.value = rec.latest;
                dialog.value = true;
            }

            async function copy(rec){
                await checkConcept(null, false)
                if(concept.value){
                    Dialog.create({
                        title: "Confirm concept overwrite",
                        message: "You already have new template concept. Do you want to overwrite it with template copy?",
                        cancel: true,
                    }).onOk(()=>{
                        _copy(rec);
                    });
                }
                else{
                    _copy(rec);
                }
            }

            function closeForm(refresh=true){
                dialog.value = false;
                revision.value = null;
                defaults.value = {};
                if(refresh){
                    getTemplates();
                }
            }

            function templateAdded(){
                closeForm(true);
                newConcept.value = false;
            }

            const user = inject("user");

            async function checkConcept(rec=null, open=true, fu=false){
                const params = {template: true};
                if(rec){
                    params["record"] = rec.id;
                }
                const res = await checkConceptCore(params, user, fu);
                // const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
                if(res){
                    concept.value = deepFreeze(res.result);
                    revision.value = deepFreeze(rec);
                    conceptChecked.value = res.time;
                    if(open){
                        dialog.value = true;
                    }
                }
                return res;
            }
            checkConcept(null, false, null).then(function(c){
                if(c && c.result){
                    newConcept.value = true;
                }
                else{
                    newConcept.value = false;
                }
            });

            function deleteTemplate(t){
                Dialog.create({
                    title: "Confirm template deletion",
                    message: "Are you sure you want to delete this template?",
                    cancel: true
                }).onOk(async function(){
                    await axios.delete(
                        await urls("notebook:delete-template", [t.id]),
                        {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    );
                    getTemplates();
                    Notify.create({
                        type: "positive",
                        message: `Template ${t.latest.label} deleted`,
                    })
                });
            }

            function updateConcept(val, rec){
                if(!rec){
                    newConcept.value = Boolean(val);
                }
                concept.value = deepFreeze(val)
            }

            const sort = ref("name");
            const sortDesc = ref(false);
            const filter = ref("");
            const filterVal = ref("");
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

            const updateFilterVal = debounce(function(){
                filterVal.value = filter.value;
            });

            function updateFilter(val){
                filter.value = val;
                updateFilterVal();
            }

            function sortVal(t){
                switch(sort.value){
                    case "name":
                        return t.latest.label;
                    case "created":
                        return t.created;
                }
            }

            const templates = computed(function(){
                const res = [];
                for(const t of _templates.value){
                    if((filterVal.value || "").trim() == '' || t.latest.label.toLowerCase().includes(filterVal.value.toLowerCase())){
                        res.push(t);
                    }
                }
                res.sort(keySort(t=>sortVal(t)));
                if(sortDesc.value){
                    res.reverse()
                }
                return deepFreeze(res);
            });

            return {
                form, dialog, templates, recView, getTemplates, closeForm, revision, defaults, copy, concept, checkConcept,
                user, deleteTemplate, newConcept, updateConcept, templateAdded, filter, //, RecordForm,
                sortBtn, updateFilter, conceptChecked, qicon
            }
        }
    }
</script>

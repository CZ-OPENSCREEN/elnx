<template>
    <div class="q-pa-sm">
        <vue-draggable
            :model-value="modelValue"
            @update:model-value="$emit('update:modelValue', $event)"
            item-key="_meta.key"
            handle=".sort-handle"
            ghost-class="bg-grey-4"
            tag="QList"
            :disabled="!edit"
        >
            <template #item="{index, element}">
                <q-item class="q-py-sm q-px-none metadata-field flex items-start grid-gap-05">
                    <div class="sx-badge fs-12 fw-500 text-center q-mt-sm" style="min-width: 30px; background-color: #d6d6d6; border-radius: 8px; padding: 2px 6px;">{{ index + 1}}</div>
                    <q-item-section>
                        <div class="row items-center q-mb-xs" style="width:100%">
                            <div class="row items-center" style="flex: 1;">
                                <q-btn flat dense @click="toggleExpand(element)" class="text-left">
                                    <span v-if="element.name?.ontology && element.name?.value?.length">
                                        {{ element.name.value[0].label }}
                                        <q-badge color="primary" text-color="white" class="q-ml-sm q-mr-xs" style="font-size: 10px; padding: 2px 4px;">
                                              {{ element.name.ontologies.join(", ") }}
                                        </q-badge>
                                    </span>
                                    <span v-else-if="typeof element.name?.value === 'string' && element.name.value.trim()">
                                        {{ element.name.value }}
                                    </span>
                                    <em v-else class="text-italic text-grey text-weight-regular">
                                        [No key]
                                    </em>
                                    <span class="text-grey text-caption q-ml-sm" style="text-transform: none;">
                                        {{ element.type }}
                                    </span>
                                    <q-icon :name="expanded.has(element._meta.key) ? 'sym_o_keyboard_arrow_down' : 'sym_o_chevron_right'" class="q-mr-sm" size="17px" />
                                </q-btn>
                            </div>
                            <div class="metadata-actions">
                                <q-icon v-if="(editTemplate && !readonly) && modelValue.length > 1" class="sort-handle q-pa-xs" name="sym_o_unfold_more" size="xs">
                                    <q-tooltip>Move row</q-tooltip>
                                </q-icon>
                                <q-btn v-if="editTemplate && !readonly" icon="sym_o_copy_all" flat dense aria-label="Clone row" @click="clone(index)">
                                    <q-tooltip>Clone row</q-tooltip>
                                </q-btn>
                                <q-btn v-if="((editTemplate && !readonly) && modelValue.length > 1) || (!element._meta.inTemplate && !readonly)" icon="sym_o_remove" flat dense aria-label="Remove row" @click="removeMetadataField(index)">
                                    <q-tooltip>Remove row</q-tooltip>
                                </q-btn>
                            </div>
                        </div>
                        <div v-show="expanded.has(element._meta.key) || errors[element._meta.key]">
                            <metadata-description-row
                                :model-value="element" @update:model-value="updateRow($event, index)" :editTemplate="editTemplate" :edit="edit"
                                :readonly="readonly" :errors="errors[element._meta.key] || {}"
                            />
                        </div>
                    </q-item-section>
                </q-item>
            </template>
        </vue-draggable>
        <div class="q-mt-xs q-pt-sm" style="border-top: dashed #d2d2d2 1px">
            <div class="row items-center justify-between q-gutter-sm">
                <q-btn v-if="(editTemplate || addField) && !readonly" icon="sym_o_add" color="accent" @click="addMeta()" label="Metadata field" aria-label="Add metadata field" />
                <div class="q-mx-xs" style="flex: 1;"></div>
                <div class="row q-gutter-sm">
                    <q-btn flat dense color="primary" icon="sym_o_keyboard_double_arrow_down" aria-label="Expand all" @click="expandAll" :disable="modelValue.length === 0" />
                    <q-btn flat dense color="primary" icon="sym_o_keyboard_double_arrow_up" aria-label="Collapse all" @click="collapseAll" :disable="modelValue.length === 0" />
                </div>
            </div>
        </div>
    </div>
</template>

<style scoped>
    .sort-handle{
        cursor: n-resize;
    }

    .metadata-field + .metadata-field{
        border-top: dashed #d2d2d2 1px;
    }

    .metadata-actions{
        display: flex;
        gap: 8px;
        align-items: center;
        margin-left: 12px;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {extend} from "quasar";
    import VueDraggable from "vuedraggable";
    import {DefaultDict, deepFreeze} from "@screenx/core/utils.js";

    import MetadataDescriptionRow from "./MetadataDescriptionRow.vue";

    import {metadataValueTypes, metaBase} from "./utils.js";

    export default {
        components: {VueDraggable, MetadataDescriptionRow},
        props: {
            edit: {
                type: Boolean,
                default: true,
            },
            editTemplate: {
              type: Boolean,
              default: false,
            },
            addField: {
              type: Boolean,
              default: true,
            },
            readonly: {
                type: Boolean,
                default: false,
            },
            modelValue: Array,
        },
        emits: ["update:modelValue"],
        setup(props, {emit}) {
            const {template, initData, editTemplate, modelValue} = toRefs(props);
            const defaultValues = {
                String: "",
                Integer: null,
                Float: null,
                Boolean: null,
                Date: null,
                Select: "",
                Ontology(){
                    return [];
                },
                Link(){
                    return {label: "", url: ""};
                },
                SXObject() {
                    return {contentType: null, pk: null, label: ""}
                }
            }
            let k = (modelValue.value.length > 0 ? Math.max(modelValue.value.map(v=>v._meta.key)) : -1) + 1;
            const errors = ref({});

            const expanded = ref(new Set());
            function addMeta(collapsed=false){
                const res = [];
                const m = {
                    _meta: {
                        key: k++,
                        inTemplate: false,
                    },
                    ...structuredClone(metaBase)
                };
                if(!collapsed){
                    expanded.value.add(m._meta.key);
                }

                emit("update:modelValue", [...modelValue.value, deepFreeze(m)]);
            }

            if(modelValue.value.length == 0){
                addMeta();
            }

            function updateRow(row, index){
                const res = [...modelValue.value];
                res[index] = deepFreeze(row);
                emit("update:modelValue", res);
            }

            function clone(idx){
                const v = [...modelValue.value];
                const tc = modelValue.value[idx];
                const cres = extend(
                    true, {}, tc,
                    {
                        _meta: {
                            key: k++,
                            inTemplate: false
                        }
                    }
                )

                v.splice(idx + 1, 0, deepFreeze(cres))
                if(expanded.value.has(tc._meta.key)){
                    expanded.value.add(cres._meta.key);
                }
                emit("update:modelValue", v);
            }


            function expandAll(){
                modelValue.value.map(v=>v._meta.key).forEach(id=>expanded.value.add(id));
            }

            function collapseAll(){
                expanded.value.clear()
            }

            function toggleExpand(e){
                const key = e._meta.key;
                if(expanded.value.has(key)){
                    expanded.value.delete(key);
                }
                else{
                    expanded.value.add(key);
                }
            }

            function validate(){
                errors.value = {};
                const errs = new DefaultDict(()=>{
                    return {};
                });
                const names = new Set();
                for(const m of modelValue.value){
                    const key = m._meta.key;
                    if(m.name.ontology ? m.name.value.length == 0 : m.name.value.trim() == ""){
                        errs[key].name = "Key cannot be empty"
                    }
                    else{
                        const name = m.name.ontology ? (m.name.value[0].iri || m.name.value[0].value) : m.name.value.trim();
                        if(names.has(name)){
                            errs[key].name = "Duplicated name";
                        }
                        names.add(name);
                    }

                    if(!editTemplate.value && m.value.required){
                        let req = false;
                        if(m.type == "Ontology"){
                            if(m.value.value.length == 0){
                                req = true;
                            }
                        }
                        else if(["Integer", "Float", "Date"].includes(m.type)){
                            if(m.value.value === null){
                                req = true;
                            }
                        }
                        else if(["String", "Select"].includes(m.type)){
                            if(m.value.value == ""){
                                req = true;
                            }
                        }


                        if(req){
                            errs[key].value = "This field is required";
                        }
                    }

                    if(m.type == "Select" && m.value.options.filter(o=>o.trim() != "").length == 0){
                        errs[key].value = "No valid choices set";
                    }

                    if(["Integer", "Float"].includes(m.type)){
                        const val = m.value.value;
                        if(val === null || val.trim() == ""){
                            // empty
                        }
                        else{
                            const nv = Number(val);

                            if(isNaN(nv)){
                                errs[key].value = "Invalid number";
                            }
                            else if(m.type == "Integer" && !Number.isInteger(nv)){
                                errs[key].value = "Invalid integer";
                            }

                            const min = [null, ""].includes(m.value.min) ? null : Number(m.value.min);
                            const max = [null, ""].includes(m.value.max) ? null : Number(m.value.max);
                            if(isNaN(min) || isNaN(max) || max < min){
                                errs[key].value = "Invalid range";
                            }
                            else if((min !== null && nv < min) || (max !== null && nv > max)){
                                errs[key].value = "Value not in range";
                            }
                        }
                    }
                }

                errors.value = {...errs};
                return Object.keys(errors.value).length == 0;
            }

            function removeMetadataField(index){
                const v = [...modelValue.value];
                v.splice(index, 1);
                emit("update:modelValue", v);
            }


            return {
                addMeta, updateRow, defaultValues, errors, clone, validate, 
                expandAll, collapseAll, removeMetadataField, expanded, toggleExpand
            }
        }
    }
</script>

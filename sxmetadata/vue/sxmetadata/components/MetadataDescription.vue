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
                                <q-btn flat dense @click="element._collapsed = !element._collapsed" class="text-left">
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
                                    <q-icon :name="element._collapsed ? 'fa fa-chevron-right' : 'fa fa-chevron-down'" class="q-mr-sm" size="17px" />
                                </q-btn>
                            </div>
                            <div class="metadata-actions">
                                <q-icon v-if="(editTemplate && !readonly) && metadata.length > 1" class="sort-handle q-pa-xs" name="fa fa-arrows-v" size="xs">
                                    <q-tooltip>Move row</q-tooltip>
                                </q-icon>
                                <q-btn v-if="editTemplate && !readonly" icon="far fa-clone" flat dense @click="clone(index)">
                                    <q-tooltip>Clone row</q-tooltip>
                                </q-btn>
                                <q-btn v-if="((editTemplate && !readonly) && metadata.length > 1) || !element._meta.inTemplate" icon="fa fa-minus" flat dense @click="removeMetadataField(index)">
                                    <q-tooltip>Remove row</q-tooltip>
                                </q-btn>
                            </div>
                        </div>
                        <div v-show="!element._collapsed || errors[element._key]">
                           <!-- <metadata-description-row
                                v-bind="element" :onUpdate="updateRow(element)" :types="types" :editTemplate="editTemplate" :edit="edit" :errors="errors[element._key] || null"
                                :readonly="readonly"
                            /> -->
                            <metadata-description-row
                                :model-value="element" @update:model-value="updateRow($event, index)" :editTemplate="editTemplate" :edit="edit"
                                :readonly="readonly"
                            />
                        </div>
                    </q-item-section>
                </q-item>
            </template>
        </vue-draggable>
        <div class="q-mt-xs q-pt-sm" style="border-top: dashed #d2d2d2 1px">
            <div class="row items-center justify-between q-gutter-sm">
                <q-btn v-if="editTemplate || addField" icon="fa fa-plus" color="accent" @click="metadata.push(addMeta())" label="Metadata field" />
                <div class="q-mx-xs" style="flex: 1;"></div>
                <div class="row q-gutter-sm">
                    <q-btn flat dense color="primary" icon="fa fa-angle-double-down" @click="expandAll" :disable="metadata.length === 0" />
                    <q-btn flat dense color="primary" icon="fa fa-angle-double-up"  @click="collapseAll" :disable="metadata.length === 0" />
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
    import {DefaultDict} from "@screenx/core/utils";

    import MetadataDescriptionRow from "./MetadataDescriptionRow";

    import {metadataValueTypes} from "./utils";

    export default {
        components: {VueDraggable, MetadataDescriptionRow},
        props: {
            // template: {
            //     type: Boolean,
            //     default: false,
            // },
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
            // initData: Array,
            readonly: {
                type: Boolean,
                default: false,
            },
            modelValue: Array,
        },
        emits: ["update:modelValue"],
        setup(props, {emit}) {
            // const types = ref([
            //     "String", "Integer", "Float", "Boolean", "Date", "Select", "Ontology", "Link", // "SXObject"
            // ]);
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
            let k = 0;

            const errors = ref({});

            function addMeta(collapsed = false){
                const res = [];
                const ks = [];
                for(const v of modelValue.value){
                    ks.push(v._meta.key);
                }
                const k = Math.max(ks);
                const m = {
                    _meta: {
                        key: k + 1,
                        inTemplate: false,
                    },
                    // _key: k++,
                    // _collapsed: collapsed,
                    type: metadataValueTypes[0],
                    name: {
                        value: "",
                        ontology: false,
                        ontologies: [],
                    },
                    value: {
                        value: "",
                        required: false,
                        min: null,
                        max: null,
                        single: true,
                        ontologies: [],
                        options: [""]
                    },
                    unit: {
                        value: null,
                        ontology: false,
                    },
                    // notInTemplate: true,
                };

                emit("update:modelValue", [...modelValue.value, m]);
            }

            const metadata = ref([]);

            // if(initData.value?.length){
            //     load(initData.value);
            // }
            // else if(editTemplate.value){
            //     metadata.value.push(addMeta(true));
            // }

            function updateRow(row, index){
                const res = [...modelValue.value];
                console.log(res);
                res[index] = row;
                emit("update:modelValue", res);
                // return function(name, val, prevVal=null){
                //     row[name] = val;
                //     if(name == "type"){
                //         const dv = defaultValues[val];
                //         row.value.value = prevVal || (typeof dv == "function" ? dv() : dv);
                //     }
                // }
            }

            function clone(idx){
                metadata.value.splice(idx + 1, 0, extend({}, metadata.value[idx], {_key: k++}))
            }

            function filerKeys(obj, keys){
                const res = {};
                const ks = new Set(keys);
                for(const k of Object.keys(obj)){
                    if(!ks.has(k)){
                        res[k] = obj[k];
                    }
                }
                return res;
            }

            function save(){
                const res = [];
                for(const m of metadata.value){
                    const kf = [];
                    if(!m.name.ontology){
                        kf.push("ontologies");
                    }

                    const vf = [];
                    let unit = true;
                    if(!["Integer", "Float"].includes(m.type)){
                        vf.push("min", "max")
                        unit = false;
                    }
                    if(m.type != "Ontology"){
                        vf.push("single", "ontologies");
                    }
                    if(m.type != "Select"){
                        vf.push("options");
                    }
                    if(m.type == "Boolean"){
                        vf.push("required");
                    }
                    const md = {
                        type: m.type,
                        name: filerKeys(m.name, kf),
                        value: filerKeys(m.value, vf),
                    };
                    if(unit){
                        md.unit = m.unit;
                    }
                    res.push(md);
                }
                return res;
            }

            // function load(data){
            //     const res = [];
            //     for(const d of data){
            //         const m = addMeta();
            //         m.type = d.type;
            //         m.name = {...m.name, ...d.name};
            //         m.value = {...m.value, ...d.value};
            //         if(d.unit){
            //             m.unit = {...m.unit, ...d.unit};
            //         }
            //         m.notInTemplate = d.notInTemplate || false;
            //         m._collapsed = true;
            //         res.push(m);
            //     }
            //     metadata.value = res;
            // }

            function expandAll(){
                for(const m of metadata.value) m._collapsed = false;
            }

            function collapseAll(){
                for(const m of metadata.value) m._collapsed = true;
            }

            function validate(){
                const errs = new DefaultDict(()=>{
                    return {};
                });
                const keys = new Set();
                for(const m of metadata.value){
                    if(m.name.ontology ? m.name.value.length == 0 : m.name.value.trim() == ""){
                        errs[m._key].name = "Key cannot be empty"
                    }
                    else{
                        const key = m.name.ontology ? (m.name.value[0].iri || m.name.value[0].value) : m.name.value.trim();
                        if(keys.has(key)){
                            errs[m._key].name = "Duplicated key";
                        }
                        keys.add(key);
                    }

                    // TODO
                    // if(!template.value && m.value.required){
                    //     let req = false;
                    //     if(m.type == "Ontology"){
                    //         if(m.value.value.length == 0){
                    //             req = true;
                    //         }
                    //     }
                    //     else if(["Integer", "Float", "Date"].includes(m.type)){
                    //         if(m.value.value === null){
                    //             req = true;
                    //         }
                    //     }
                    //     else if(["String", "Select"].includes(m.type)){
                    //         if(m.value.value == ""){
                    //             req = true;
                    //         }
                    //     }


                    //     if(req){
                    //         errs[m._key].value = "This field is required";
                    //     }
                    // }

                    if(m.type == "Select" && m.value.options.filter(o=>o.trim() != "").length == 0){
                        errs[m._key].value = "No valid choices set";
                    }

                    if(["Integer", "Float"].includes(m.type)){
                        const val = m.value.value;
                        if(val === null || val.trim() == ""){
                            // empty
                        }
                        else{
                            const nv = Number(val);

                            if(isNaN(nv)){
                                errs[m._key].value = "Invalid number";
                            }
                            else if(m.type == "Integer" && Number.isInteger()){
                                errs[m._key].value = "Invalid integer";
                            }



                            const min = [null, ""].includes(m.value.min) ? null : Number(m.value.min);
                            const max = [null, ""].includes(m.value.max) ? null : Number(m.value.max);
                            if(isNaN(min) || isNaN(max) || max < min){
                                errs[m._key].value = "Invalid range";
                            }
                            else if((min !== null && nv < min) || (max !== null && nv > max)){
                                errs[m._key].value = "Value not in range";
                            }
                        }
                    }
                }

                errors.value = {...errs};
                return Object.keys(errors.value).length == 0;
            }

            function removeMetadataField(index){
                emit("update:modelValue", [modelValue.value.slice(index, index + 1)])
                // const removed = metadata.value[index];
                // if (removed && errors.value[removed._key]) {
                //     delete errors.value[removed._key];
                // }
                // metadata.value.splice(index, 1);
            }


            return {
                metadata, addMeta, updateRow, /*types,*/ defaultValues, errors, clone, save, /*load,*/ validate, 
                expandAll, collapseAll, removeMetadataField
            }
        }
    }
</script>
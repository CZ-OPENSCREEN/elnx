<template>
    <div>
        <vue-draggable
            v-model="metadata"
            item-key="_key"
            handle=".sort-handle"
            ghost-class="bg-grey-4"
            tag="QList"
            :disabled="!edit"
        >
            <template #item="{index, element}">
                <q-item>
                    <q-item-section>
                        <metadata-description-row
                            v-bind="element" :onUpdate="updateRow(element)" :types="types" :edit="edit" :errors="errors[element._key] || null"
                            :readonly="readonly"
                        >
                            <template #start v-if="edit && !readonly && metadata.length > 1">
                                <q-icon class="sort-handle q-pa-xs" name="fa fa-arrows-v" size="xs">
                                    <q-tooltip>Move row</q-tooltip>
                                </q-icon>
                            </template>
                            <template v-if="edit && !readonly" #end>
                                <q-btn icon="far fa-clone" flat dense @click="clone(index)">
                                    <q-tooltip>Clone row</q-tooltip>
                                </q-btn>
                                <q-btn v-if="metadata.length > 1" icon="fa fa-minus" flat dense @click="metadata.splice(index, 1)">
                                    <q-tooltip>Remove row</q-tooltip>
                                </q-btn>
                            </template>
                        </metadata-description-row>
                    </q-item-section>
                </q-item>
            </template>
        </vue-draggable>
        <q-btn v-if="edit && !readonly" icon="fa fa-plus" flat @click="metadata.push(addMeta())" label="Add metadata"></q-btn>
    </div>
</template>

<style scoped>
    .sort-handle{
        cursor: n-resize;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {extend} from "quasar";
    import VueDraggable from "vuedraggable";
    import {DefaultDict} from "@screenx/core/utils";

    import MetadataDescriptionRow from "./MetadataDescriptionRow";

    export default {
        components: {VueDraggable, MetadataDescriptionRow},
        props: {
            template: {
                type: Boolean,
                default: false,
            },
            edit: {
                type: Boolean,
                default: false,
            },
            initData: Array,
            readonly: {
                type: Boolean,
                default: false,
            }
        },
        setup(props){
            const types = ref([
                "String", "Integer", "Float", "Boolean", "Date", "Select", "Ontology"
            ]);
            const {template, initData} = toRefs(props);
            const defaultValues = {
                String: "",
                Integer: null,
                Float: null,
                Boolean: false,
                Date: null,
                Select: "",
                Ontology(){
                    return [];
                }
            }
            let k = 0;

            const errors = ref({});

            function addMeta(){
                return {
                    _key: k++,
                    type: types.value[0],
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
                    }
                };
            }

            const metadata = ref([]);
            if(initData.value?.length){
                metadata.value = [...initData.value];
            }
            else{
                metadata.value.push(addMeta());
            }

            function updateRow(row){
                return function(name, val, prevVal=null){
                    row[name] = val;
                    if(name == "type"){
                        const dv = defaultValues[val];
                        row.value.value = prevVal || (typeof dv == "function" ? dv() : dv);
                    }
                }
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

            function load(data){
                const res = [];
                for(const d of data){
                    const m = addMeta();
                    m.type = d.type;
                    m.name = {...m.name, ...d.name};
                    m.value = {...m.value, ...d.value};
                    if(d.unit){
                        m.unit = {...m.unit, ...d.unit};
                    }
                    res.push(m);
                }
                metadata.value = res;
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

                    if(!template.value && m.value.required){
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
                            errs[m._key].value = "This field is required";
                        }
                    }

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

            return {
                metadata, addMeta, updateRow, types, defaultValues, errors, clone, save, load, validate
            }
        }
    }
</script>
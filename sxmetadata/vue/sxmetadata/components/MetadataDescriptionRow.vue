<template>
    <div class="flex grid-gap-05 items-center no-wrap">
        <div class="flex items-center grid-gap-05 justify-between full-width no-wrap">
            <div class="flex grid-gap-05 sx-form items-center">
                <slot name="start"></slot>

                 <!--  KEY ELELEMENTS -->
                <component :is="nameType" v-bind="nameProps()" v-if="edit_template || not_in_template" :readonly="readonly" dense class="key-field">
                    <template #append>
                        <q-btn ref="keyElm" icon="far fa-sliders-h" flat dense size="sm" @click="keyMenu=!keyMenu">
                            <q-tooltip>Key options</q-tooltip>
                        </q-btn>
                    </template>
                </component>
                <div v-else-if="errors?.name" class="name-err">{{errors?.name}}</div>
                <!--<div class="key-text sx-badge bg-grey-4 text-sx-black" v-else>{{name.ontology ? name.value.length ? name.value[0].label : "" : name.value.trim() || "-- EMPTY --"}}</div>-->

                <q-menu v-model="keyMenu" no-parent-event :target="keyElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle label="Use ontology" :model-value="name.ontology"
                                    @update:model-value="updateNameOnto"
                                ></q-toggle>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="name.ontology">
                            <q-item-section>
                                <ontology-autocomplete
                                    :model-value="name.ontologies" label="Select ontologies" all-btn dense
                                    @update:model-value="updateAttr('name', name, 'ontologies', $event.map(v=>v.value || v))"
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <!-- TYPE SELECT -->

                <q-select v-if="edit_template || not_in_template" :readonly="readonly" label="Type" :options="types" :model-value="type" @update:model-value="updateType" dense style="width: 105px; height: 3rem;" class="type-field">
                    <q-tooltip>{{ typeDescriptions[type] }}</q-tooltip>
                </q-select>

                <!-- VALUES -->

                <link-input v-if="type === 'Link'" :model-value="value.value" @update:model-value="updateAttr('value', value, 'value', $event)" />

                <q-input v-else-if="type === 'Select' && addNewOptionMode" dense v-model="newOptionInput" label="Enter new option" autofocus class="val-input" :class="{'new-option-input': addNewOptionMode}" >
                    <template #append>
                        <q-btn flat round icon="fa fa-check" size="xs" :disable="!newOptionInput.trim()" @click.stop="confirmNewOption"/>
                        <q-btn flat round icon="fa fa-times" size="xs" @click.stop="resetNewOptionInput"/>
                    </template>
                </q-input>

                <component v-else :is="valType" dense label-slot v-bind="valueProps()" class="val-input">
                    <template #label>
                        <template v-if="type == 'Ontology' && value.ontologies.length == 0">Select ontologies</template>
                        <template v-else>Value {{ labelAdd }}</template>
                        <span class="required" v-if="value.required">*</span>
                        <template v-if="type=='Ontology'">[{{value.ontologies.join(", ")}}]</template>
                    </template>
                    <template v-if="type=='Select'" #option="scope">
                        <q-item v-bind="scope.itemProps">
                            <q-item-section>
                                <span :class="scope.opt === ADD_OPTION_LABEL ? 'text-secondary' : ''">{{ scope.opt }}</span>
                            </q-item-section>
                            <q-item-section side v-if="scope.opt !== ADD_OPTION_LABEL">
                                <q-btn flat round icon="fa fa-minus" size="xs" @click.stop="deleteOption(scope.opt)"/>
                            </q-item-section>
                        </q-item>
                    </template>
                    <q-menu v-if="type=='Date'">
                        <div class="flex">
                            <q-date v-model="dateValue"></q-date>
                            <q-time v-model="timeValue"></q-time>
                        </div>
                        <div class="row justify-end q-pa-sm">
                            <q-btn flat size="sm" @click="clearDateTime">Clear</q-btn>
                        </div>
                    </q-menu>
                    <template #append v-if="edit_template || not_in_template">
                        <q-btn ref="valElm" icon="far fa-sliders-h" size="sm" flat dense @click.stop="valMenu=!valMenu">
                            <q-tooltip>Value options</q-tooltip>
                        </q-btn>
                    </template>
                </component>
                        
                <q-menu v-model="valMenu" no-parent-event :target="valElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle label="Required" :model-value="value.required" :disable="readonly"
                                    @update:model-value="updateAttr('value', value, 'required', $event)"
                                ></q-toggle>
                                <q-toggle label="Single value" :model-value="value.single" v-if="type=='Ontology'"
                                    @update:model-value="updateAttr('value', value, 'single', $event)" :disable="readonly"
                                ></q-toggle>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="numTypes.has(type)">
                            <q-item-section>
                                <div class="row">
                                    <q-input label=Min :model-value="value.min" class="col" type="number"
                                        @update:model-value="updateAttr('value', value, 'min', $event)"
                                        :readonly="!edit"
                                    />
                                    <q-input label=Max :model-value="value.max" class="col" type="number"
                                        @update:model-value="updateAttr('value', value, 'max', $event)"
                                        :readonly="!edit"
                                    />
                                </div>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="type == 'Ontology'">
                            <q-item-section>
                                <ontology-autocomplete
                                    :model-value="value.ontologies" label="Select ontologies" all-btn :readonly="!edit"
                                    @update:model-value="updateAttr('value', value, 'ontologies', $event.map(v=>v.value || v))"
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <div v-if="numTypes.has(type) && (edit_template || not_in_template)">
                    <component v-show="showUnit" :is="unitType" v-bind="unitProps()" :readonly="readonly" dense >
                            <template #append>
                                <q-btn ref="unitElm" icon="far fa-sliders-h" flat dense size="sm" @click="unitMenu=!unitMenu">
                                    <q-tooltip>Unit options</q-tooltip>
                                </q-btn>
                                <q-btn icon="fa fa-times" flat dense size="sm" @click="resetUnit" class="q-ml-xs">
                                    <q-tooltip>Remove unit</q-tooltip>
                                </q-btn>
                            </template>
                    </component>
                    <q-btn v-if="!showUnit" dense rounded @click="showUnit = true" label="Add unit" icon="fa fa-plus" style="font-size: x-small; text-transform: none;" text-color="secondary" />
                </div>

                <div v-else-if="errors?.name" class="name-err">{{errors?.name}}</div>

                <q-menu v-model="unitMenu" no-parent-event :target="unitElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle :model-value="unit.ontology" @update:model-value="updateUnitOnto">
                                    <span>
                                        Use <span class="text-secondary"><b>Units of measurement ontology</b></span>
                                    </span>
                                </q-toggle>
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>
            </div>
            <slot name="end">
            </slot>
        </div>
    </div>
</template>

<style scoped>
    .required{
        color: var(--q-negative);
    }

    .val-input{
        min-width: 200px;
    }

    .key-text{
        /*padding: 0.25rem;*/
        font-weight: 500;
        font-size: 1rem;
    }

    .name-err{
        color: var(--q-negative);
    }

    .key-field {
        border: 2px solid grey;
    }

    .type-field {
        border-width: 2px 0 0 0;
        border-style: solid;
        border-color: grey;
    }
</style>

<script>
    import {ref, toRefs, watch, computed, nextTick} from "vue";
    import { date, QSelect, QInput, QToggle } from 'quasar';
    import OntologySelect from "@screenx/ontology/components/OntologySelect";
    import OntologyAutocomplete from "@screenx/ontology/components/OntologyAutocomplete";
    import LinkInput from "./LinkInput.vue";
    import SXObjectInput from "./SXObjectInput.vue";

    export default  {
        components: {LinkInput, OntologySelect, OntologyAutocomplete, SXObjectInput},
        props: {
            type: String,
            name: Object,
            value: Object,
            unit: Object,
            types: Object,
            errors: Object,
            edit: {
                type: Boolean,
                default: true,
            },
            edit_template: {
                type: Boolean,
                default: false,
            },
            readonly: {
                type: Boolean,
                default: false,
            },
            not_in_template: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["update"],
        setup(props, {emit}){
            const {name, type, value, unit, errors, readonly, edit} = toRefs(props);

            const numTypes = new Set(["Integer", "Float"]);

            const type2val = {};
            function updateType(val){
                type2val[type.value] = value.value.value;
                emit('update', 'type', val, type2val[val] || null);
            }
            const nameVals = {
                "true": [],
                "false": "",
            }

            const ADD_OPTION_LABEL = "Add new option";

            const typeDescriptions = {
                "String": "Free text input",
                "Integer": "Whole number",
                "Float": "Decimal number",
                "Boolean": "True/False value",
                "Date": "Date and time",
                "Select": "Choose from predefined options",
                "Ontology": "Select from ontology terms",
                "Link": "URL or hyperlink",
                "SXObject": "Reference to another object"
            };

            const showUnit = ref(
                unit.value.ontology
                    ? !!unit.value.iri
                    : !!unit.value.value
            );

            function updateNameOnto(val){
                nameVals[!val] = name.value.value;
                const nv = {...name.value};
                nv.ontology = val;
                nv.value = nameVals[val];
                emit("update", "name", nv);
                // updateAttr('value', value, 'required', val);
            }

            function updateUnitOnto(val){
                const uv = {...unit.value};
                uv.ontology = val;
                if(!val){
                    uv.value = null;
                    uv.iri = null;
                } else {
                    uv.iri = null;
                }
                emit("update", "unit", uv);
            }

            const selectOptions = computed(function(){
                const userOptions = value.value.options.filter(v=>v.trim());
                return [ADD_OPTION_LABEL, ...userOptions];
            });

            function filterOntoValue(val){
                const res = [];
                for(const v of val){
                    const fv = {};
                    for(const a of ["value", "label", "ontology"]){
                        fv[a] = v[a]
                    }
                    res.push(fv)
                }
                return res;
            }

            const labelAdd = ref("");

            function valueProps(){
                const ret = {
                    modelValue: value.value.value,
                    "onUpdate:modelValue"(val){
                        if(type.value == "Ontology"){
                            val = filterOntoValue(val)
                        }
                        if(type.value == "Select"){
                            addNewOption(val)
                        } else {
                            updateAttr("value", value.value, "value", val);
                        }
                    },
                };
                labelAdd.value = "";
                if(readonly.value){
                    ret.readonly = true;
                }
                if(numTypes.has(type.value)){
                    ret.type = "number";
                    const addArray = [];
                    const {min, max} = value.value;
                    if(min !== null && min != ""){
                        ret.min = value.value.min;
                        addArray.push(String(value.value.min));
                    }
                    else{
                        addArray.push("-∞");
                    }

                    if(max !== null && max != ""){
                        ret.max = value.value.max;
                        addArray.push(String(value.value.max));
                    }
                    else{
                        addArray.push("∞");
                    }
                    if(ret.min !== undefined || ret.max !== undefined){
                        labelAdd.value = addArray.join(" - ");
                    }
                }
                else if(type.value == "Date"){
                    ret.readonly = true;
                }
                else if(type.value == "Select"){
                    setCustomClearAble(ret);
                    if(addNewOptionMode.value){
                        ret.modelValue = newOptionInput.value;
                        ret["onUpdate:modelValue"] = (val) => {
                            newOptionInput.value = val;
                        };
                    } else {
                        ret.options = selectOptions.value;
                    }
                }
                else if(type.value == "Ontology"){
                    const onts = value.value.ontologies;
                    ret.service = "ols";
                    ret.ontology = onts;
                    ret.maxValues = value.value.single ? 1 : 0;
                    ret.readonly = onts.length == 0;
                    if(value.value.required){
                        ret.required = true;
                    }
                }
                else if(type.value == "Boolean"){
                    ret.options = [
                        {label: "True", value: true},
                        {label: "False", value: false},
                    ];
                    setCustomClearAble(ret);
                 /* if(!value.value.required){
                        ret.options.unshift({label: "None", value: null});
                    } */
                }

                if(errors.value?.value){
                    ret.error = true;
                    ret.errorMessage = errors.value.value;
                }

                return ret;
            }

            const addNewOptionMode = ref(false);
            const newOptionInput = ref("");
            const newOptionRef = ref(null);

            function setCustomClearAble(ret) {
                ret.clearable = true;
            }

            function resetNewOptionInput() {
                addNewOptionMode.value = false;
                newOptionInput.value = "";
            }

            function addNewOption(newVal){
                if(newVal === ADD_OPTION_LABEL){
                    addNewOptionMode.value = true;
                    newOptionInput.value = "";
                    nextTick(() => {
                        if (newOptionRef.value) newOptionRef.value.focus();
                    });
                } else {
                    addNewOptionMode.value = false;
                    updateAttr("value", value.value, "value", newVal);
                }
            }

            function confirmNewOption(){
                const v = newOptionInput.value.trim();
                if(!v) return;

                const existing = value.value.options.map(o => o.trim());
                if(existing.includes(v)){
                    updateAttr("value", value.value, "value", v);
                    resetNewOptionInput();
                    return;
                }

                const newValue = {...value.value, options: [...value.value.options, v], value: v};
                emit("update", "value", newValue);

                resetNewOptionInput();
            }

            function deleteOption(opt) {
                const newOptions = value.value.options.filter(o => o !== opt);
                const newValue = {
                    ...value.value,
                    options: newOptions
                };
                if (value.value.value === opt) {
                    newValue.value = "";
                }
                emit("update", "value", newValue);
            }

            function nameProps(){
                let label = "Key";
                const res = {
                    modelValue: name.value.value,
                    "onUpdate:modelValue"(val){
                        if(name.value.ontology){
                            val = filterOntoValue(val);
                        }
                        updateAttr("name", name.value, "value", val);
                    },
                    allowDropdown: false,
                };
                if(name.value.ontology){
                    // res.is = "OntologySelect";
                    const onts = name.value.ontologies;
                    if(onts.length){
                        label = `${label} [${onts.join(', ')}]`
                    }
                    res.ontology = onts;
                    res.service = "ols";
                    res.maxValues = 1;
                    if(onts.length == 0){
                        res.readonly = true;
                        label = "Select ontologies";
                    }
                }
                res.label = label;

                if(errors.value?.name){
                    res.error = true;
                    res.errorMessage = errors.value.name;
                }

                return res;
            }

            function unitProps(){
                const res = {
                    "onUpdate:modelValue"(val){
                        if(unit.value.ontology){
                            if(val.length){
                                const v = val[0];
                                emit("update", "unit", {value: v.label, iri: v.value, ontology: true});
                            } else {
                                emit("update", "unit", {value: null, iri: null, ontology: true});
                            }
                        } else {
                            updateAttr("unit", unit.value, "value", val);
                        }
                    },
                    label: "Unit",
                };

                if(unit.value.ontology){
                    res.modelValue = unit.value.iri ? [{value: unit.value.iri, label: unit.value.value}] : [];
                    res.ontology = ["uo"];
                    res.service = "ols";
                    res.maxValues = 1;
                    res.allowDropdown = false;
                } else {
                    res.modelValue = unit.value.value || "";
                }

                return res;
            }

            function updateAttr(name, obj, attr, val){
                const nval = {...obj};
                nval[attr] = val;
                emit("update", name, nval);
            }

            function updateUnit(val){
                if(val.length){
                    val = val[0];
                    emit("update", "unit", {value: val.label, iri: val.custom ?  null : val.value});
                }
                else{
                    emit("update", "unit", {value: null, iri: null});
                }
            }

            const keyMenu = ref(false);
            const keyElm = ref(null);

            const unitMenu = ref(false);
            const unitElm = ref(null);

            // const now = Date.now();
            // const dateValue = date.formatDate("YYYY/MM/DD");
            const dateValue = ref(null);
            const timeValue = ref("00:00");
            if(type.value == "Date" && value.value.value){
                const val = value.value.value;
                const dv = date.extractDate(val, "YYYY/MM/DD HH:mm");
                dateValue.value = date.formatDate(val, "YYYY/MM/DD");
                timeValue.value = date.formatDate(val, "HH:mm");
            }

            watch([dateValue, timeValue], () => {
                if (dateValue.value && timeValue.value) {
                    updateAttr("value", value.value, "value", `${dateValue.value} ${timeValue.value}`)
                } else {
                    updateAttr("value", value.value, "value", "")
                }
            });

            const valMenu = ref(false);
            const valElm = ref(null);

            const valType = computed(function(){
                switch(type.value){
                    case "Boolean":
                    case "Select":
                        return QSelect;
                    case "Ontology":
                        return OntologySelect;
                    case "Link":
                        return LinkInput;
                    case "SXObject":
                        return SXObjectInput;
                }
                return QInput;
            });

            const nameType = computed(function(){
                return name.value.ontology ? OntologySelect : QInput;
            })
            const unitType = computed(function(){
                return unit.value.ontology? OntologySelect : QInput;
            })

            function ontologyAcValue(val){
                return
            }

            function updateOntologyAc(attr, obj, val){
                updateAttr(attr, obj, 'ontologies', val.map(v=>v.value));
            }

            function clearDateTime() {
                dateValue.value = "";
                timeValue.value = "";
            }

            function resetUnit() {
                showUnit.value = false;
                if (unit.value.ontology) {
                    emit("update", "unit", {value: null, iri: null, ontology: true});
                } else {
                    updateAttr("unit", unit.value, "value", "");
                }
            }

            return {
                valueProps, nameProps, updateAttr, keyMenu, keyElm, numTypes, updateType,
                dateValue, timeValue, updateUnit, valMenu, valElm,
                valType, updateNameOnto, selectOptions, nameType, updateOntologyAc, ontologyAcValue,
                filterOntoValue, labelAdd, unitType, unitElm, unitMenu, unitProps,
                updateUnitOnto, typeDescriptions, addNewOption, confirmNewOption, 
                resetNewOptionInput, addNewOptionMode, newOptionInput, newOptionRef, deleteOption, ADD_OPTION_LABEL,
                showUnit, clearDateTime, resetUnit,
            }
        }
    }
</script>
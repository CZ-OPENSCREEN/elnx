<template>
    <div class="flex grid-gap-05 items-center no-wrap">
        <div class="flex items-center grid-gap-05 justify-between full-width no-wrap">
            <div class="flex grid-gap-05 sx-form items-center">
                <slot name="start"></slot>

                {{modelValue}}

                 <!--  KEY ELELEMENTS -->
                <component :is="nameType" v-bind="nameProps" v-if="editTemplate || notInTemplate" :readonly="readonly" dense class="key-field">
                    <template #append>
                        <q-btn ref="keyElm" icon="far fa-sliders-h" flat dense size="sm" @click="keyMenu=!keyMenu">
                            <q-tooltip>Key options</q-tooltip>
                        </q-btn>
                    </template>
                </component>

                <q-menu v-model="keyMenu" no-parent-event :target="keyElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                    <!-- :model-value="name.ontology"
                                    @update:model-value="updateNameOnto" -->
                                <q-toggle label="Use ontology" 
                                    v-bind="not"
                                ></q-toggle>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="modelValue.name.ontology">
                            <q-item-section>
                                    <!-- :model-value="modelValue.name.ontologies"
                                    @update:model-value="updateAttr('name', name, 'ontologies', $event.map(v=>v.value || v))" -->
                                    <!-- v-bind="getModelValue('name.ontologies', (a, b)=>a.name.ontologies=b.map(v=>v.value))" -->
                                <ontology-autocomplete
                                    :model-value="nameOnto" @update:model-value="updateNameOnto"
                                    label="Select ontologies" all-btn dense
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <!-- TYPE SELECT -->

                <q-select
                    v-if="editTemplate || notInTemplate" :readonly="readonly" label="Type"
                    :options="types" dense style="width: 105px; height: 3rem;" class="type-field"
                    v-bind="typeProps"
                >
                    <q-tooltip>{{ typeDescriptions[modelValue.type] }}</q-tooltip>
                </q-select>

                <!-- VALUES -->

                <link-input v-if="type === 'Link'" v-bind="getModelValue('value.value')" />

                <q-input v-else-if="type === 'Select' && addNewOptionMode" dense v-model="newOptionInput" label="Enter new option" autofocus class="val-input" :class="{'new-option-input': addNewOptionMode}" >
                    <template #append>
                        <q-btn flat round icon="fa fa-check" size="xs" :disable="!newOptionInput.trim()" @click.stop="confirmNewOption"/>
                        <q-btn flat round icon="fa fa-times" size="xs" @click.stop="resetNewOptionInput"/>
                    </template>
                </q-input>

                <component v-else :is="valType" dense label-slot v-bind="valueProps" class="val-input">
                    <template #label>
                        <template v-if="type == 'Ontology' && modelValue.value.ontologies.length == 0">Select ontologies</template>
                        <template v-else>Value {{ labelAdd }}</template>
                        <span class="required" v-if="modelValue.value.required">*</span>
                        <template v-if="type=='Ontology'">[{{modelValue.value.ontologies.join(", ")}}]</template>
                    </template>
                    <template v-if="type=='Select' || type=='Boolean'" #option="scope">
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
                    <template #append v-if="editTemplate || notInTemplate">
                        <q-btn ref="valElm" icon="far fa-sliders-h" size="sm" flat dense @click.stop="valMenu=!valMenu">
                            <q-tooltip>Value options</q-tooltip>
                        </q-btn>
                    </template>
                </component>
                        
                <q-menu v-model="valMenu" no-parent-event :target="valElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                    <!-- :model-value="value.required"
                                    @update:model-value="updateAttr('value', value, 'required', $event)" -->
                                <q-toggle label="Required"
                                    :disable="readonly" v-bind="getModelValue('value.required')"
                                ></q-toggle>
                                    <!-- @update:model-value="updateAttr('value', value, 'single', $event)"
                                    :model-value="value.single"
                                -->
                                <q-toggle label="Single value"
                                    v-if="type=='Ontology'" 
                                    :disable="readonly"
                                    v-bind="getModelValue('value.single')"
                                ></q-toggle>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="numTypes.has(type)">
                            <q-item-section>
                                <div class="row">
                                        <!-- :model-value="value.min"
                                        @update:model-value="updateAttr('value', value, 'min', $event)" -->
                                    <q-input
                                        label=Min
                                        v-bind="getModelValue('value.min')"
                                        class="col" type="number"
                                        :readonly="!edit"
                                    />
                                        <!-- :model-value="value.max"
                                        @update:model-value="updateAttr('value', value, 'max', $event)" -->
                                    <q-input
                                        label=Max
                                        v-bind="getModelValue('value.max')"
                                        class="col" type="number"
                                        :readonly="!edit"
                                    />
                                </div>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="type == 'Ontology'">
                            <q-item-section>
                                    <!-- :model-value="value.ontologies"
                                    @update:model-value="updateAttr('value', value, 'ontologies', $event.map(v=>v.value || v))" -->
                                <ontology-autocomplete
                                    :model-value="valOnto" @update:model-value="updateValOnto"
                                    label="Select ontologies" all-btn :readonly="!edit"
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <div v-if="numTypes.has(type) && (editTemplate || notInTemplate)">
                    <component v-show="showUnit" :is="unitType" v-bind="unitProps" :readonly="readonly" dense >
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

                <!-- <div v-else-if="errors?.name" class="name-err">{{errors?.name}}</div> -->

                <q-menu v-model="unitMenu" no-parent-event :target="unitElm || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle v-bind="unitOntoProps">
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
    import {ref, toRefs, watch, computed, nextTick, reactive} from "vue";
    import { date, QSelect, QInput, debounce } from 'quasar';
    import OntologySelect from "@screenx/ontology/components/OntologySelect";
    import OntologyAutocomplete from "@screenx/ontology/components/OntologyAutocomplete";
    import LinkInput from "./LinkInput.vue";
    import {metadataValueTypes, typeDescriptions} from "./utils";
    //import SXObjectInput from "./SXObjectInput.vue";

    export default  {
        components: {LinkInput, OntologySelect, OntologyAutocomplete, /*SXObjectInput*/},
        props: {
            // type: String,
            // name: Object,
            // value: Object,
            // unit: Object,
            // types: Object,
            // errors: Object,
            edit: {
                type: Boolean,
                default: true,
            },
            editTemplate: {
                type: Boolean,
                default: false,
            },
            readonly: {
                type: Boolean,
                default: false,
            },
            modelValue: Object,
            // notInTemplate: {
            //     type: Boolean,
            //     default: false,
            // }
        },
        // emits: ["update"],
        emits: ["update:modelValue"],
        setup(props, {emit}){
            // const {name, type, value, unit, errors, readonly, edit, notInTemplate} = toRefs(props);

            const {readonly, edit, modelValue} = toRefs(props);
            const numTypes = new Set(["Integer", "Float"]);
            const nameOnto = ref([...modelValue.value.name.ontologies]);
            const valOnto = ref([...modelValue.value.value.ontologies]);

            const type2val = {};
            // function updateType(val){
            //     type2val[type.value] = value.value.value;
            //     emit('update', 'type', val, type2val[val] || null);
            // }
            const nameVals = {
                "true": [],
                "false": "",
            }

            const ADD_OPTION_LABEL = "Add new option";

            // const typeDescriptions = {
            //     "String": "Free text input",
            //     "Integer": "Whole number",
            //     "Float": "Decimal number",
            //     "Boolean": "True/False value",
            //     "Date": "Date and time",
            //     "Select": "Choose from predefined options",
            //     "Ontology": "Select from ontology terms",
            //     "Link": "URL or hyperlink",
            //     //"SXObject": "Reference to another object"
            // };

            
            // const showUnit = computed(function(){
            //     const unit = modelValue.value.unit;
            //     return unit.ontology ? !!unit.iri : !!unit.value;
            // });
            // ref(
            //     unit.value.ontology
            //         ? !!unit.value.iri
            //         : !!unit.value.value
            // );

            function updateNameOnto(val){
                nameOnto.value = val;
                modelValue.value.name.ontologies = val.map(k=>k.value);
                // nameVals[!val] = name.value.value;
                // const nv = {...name.value};
                // nv.ontology = val;
                // nv.value = nameVals[val];
                // emit("update", "name", nv);
                // updateAttr('value', value, 'required', val);
            }

            function updateValOnto(val){
                valOnto.value = val;
                modelValue.value.value.ontologies = val.map(k=>k.value);
            }

            const unitOntoProps = computed(function(){
                const res = getModelValue(
                    "unit.ontology",
                    function(r, val){
                        const uv = {...unit.value};
                        uv.ontology = val;
                        unitOntoVal.value = [];
                        if(!val){
                            uv.value = null;
                            uv.iri = null;
                        } else {
                            uv.iri = null;
                        }
                        r.unit = uv;
                    }
                )
                return res;
            });

            function updateUnitOnto(val){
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

            const valueProps = computed(function(){
                // const ret = {
                //     modelValue: value.value.value,
                //     "onUpdate:modelValue"(val){
                //         if(type.value == "Ontology"){
                //             val = filterOntoValue(val)
                //         }
                //         if(type.value == "Select"){
                //             addNewOption(val)
                //         } else {
                //             updateAttr("value", value.value, "value", val);
                //         }
                //     },
                // };
                const ret = getModelValue("value.value");
                labelAdd.value = "";
                if(readonly.value){
                    ret.readonly = true;
                }
                // if(type.value == "Link"){
                //     modelValue.value.value.value = {};
                // }
                // else{
                //     modelValue.value.value.value = "";
                // }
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
                    // ret.modelValue = valOnto;
                    // ret["update:modelValue"] = function(val){
                    //     valOnto.value = val;
                    //     modelValue.value.ontologies = valOnto.value = val.map(v=>v.value);
                    // }
                }
                else if(type.value == "Boolean"){
                    ret.options = [
                        "True",
                        "False"
                    ];
                    setCustomClearAble(ret);
                 /* if(!value.value.required){
                        ret.options.unshift({label: "None", value: null});
                    } */
                }

                // if(errors.value?.value){
                //     ret.error = true;
                //     ret.errorMessage = errors.value.value;
                // }

                return ret;
            });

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

            function getModelValue(key, value=null, db=false){
                const mv = computed(function(){
                    let v = modelValue.value;
                    for(const k of key.split(".")){
                        v = v[k];
                    }
                    return v
                });

                function umv(val){
                    // const vc = {...modelValue.value};
                    // const vc = structuredClone(modelValue.value);
                    if(value){
                        value(modelValue.value, val);
                    }
                    else{
                        let v = modelValue.value;
                        const ks = key.split(".");
                        for(let i = 0; i<ks.length - 1; i++){
                            v = v[ks[i]];
                        }
                        v[ks[ks.length - 1]] = val
                        console.log(modelValue.value.value);
                    }
                    // console.log(vc);
                    // emit("update:modelValue", modelValue.value);
                }

                const umvf = db ? debounce(umv) : umv;

                return reactive({
                    modelValue: mv,
                    "onUpdate:modelValue": umvf
                });
            }

            const not = getModelValue("name.ontology");

            const nameProps = computed(function(){
                let label = "Key";
                const res = {
                    // modelValue: name.value.value,
                    // "onUpdate:modelValue"(val){
                    //     if(name.value.ontology){
                    //         val = filterOntoValue(val);
                    //     }
                    //     updateAttr("name", name.value, "value", val);
                    // },
                    // allowDropdown: false,
                    ...getModelValue("name.value", null, true),
                };
                if(modelValue.value.name.ontology){
                    // res.is = "OntologySelect";
                    const onts = modelValue.value.name.ontologies;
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

                // if(errors.value?.name){
                //     res.error = true;
                //     res.errorMessage = errors.value.name;
                // }

                return res;
            })

            const unitOntoVal = ref([]);
            

            const unitProps = computed(function(){


                // const res = {
                //     "onUpdate:modelValue"(val){
                //     },
                //     label: "Unit",
                // };
                let res;
                if(unit.value.ontology){
                    res = reactive({});
                    res.modelValue = unitOntoVal;
                    res["onUpdate:modelValue"] = function(val){
                        unitOntoVal.value = val;
                        if(val.length){
                            const v = val[0];
                            modelValue.value.unit = {iri: v.value, label: v.label, ontology: true}
                        }
                    }
                    // modelValue.value = unit.value.iri ? [{value: unit.value.iri, label: unit.value.value}] : [];
                    res.ontology = ["uo"];
                    res.service = "ols";
                    res.maxValues = 1;
                    res.allowDropdown = false;
                } else {
                    res = getModelValue(
                        "unit.value",
                        function(r, val){
                            if(unit.value.ontology){
                                if(val.length){
                                    const v = val[0];
                                    r.unit = {value: v.label, iri: v.value, ontology: true};

                                    // emit("update", "unit", {value: v.label, iri: v.value, ontology: true});
                                } else {
                                    r.unit = {value: null, iri: null, ontology: true};
                                    // emit("update", "unit", {value: null, iri: null, ontology: true});
                                }
                            } else {
                                r.unit.value = val;
                                // updateAttr("unit", unit.value, "value", val);
                            }
                        }
                    )
                    // res.modelValue = unit.value.value || "";
                }

                res.label = "Unit";
                return res;
            });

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
            // if(type.value == "Date" && value.value.value){
            //     const val = value.value.value;
            //     const dv = date.extractDate(val, "YYYY/MM/DD HH:mm");
            //     dateValue.value = date.formatDate(val, "YYYY/MM/DD");
            //     timeValue.value = date.formatDate(val, "HH:mm");
            // }

            watch([dateValue, timeValue], () => {
                if (dateValue.value && timeValue.value) {
                    value.value.value = `${dateValue.value} ${timeValue.value}`;
                    // updateAttr("value", value.value, "value", `${dateValue.value} ${timeValue.value}`)
                } else {
                    value.value.value = `${dateValue.value} ${timeValue.value}`;
                    // updateAttr("value", value.value, "value", "")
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
                    /*case "SXObject":
                        return SXObjectInput;*/
                }
                return QInput;
            });

            const nameType = computed(function(){
                return modelValue.value.name.ontology ? OntologySelect : QInput;
            })
            const unitType = computed(function(){
                return modelValue.value.unit.ontology ? OntologySelect : QInput;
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

            const type = computed(()=>modelValue.value.type);
            const typeDesc = computed(()=>typeDescriptions[type.value]);
            const value = computed(()=>modelValue.value.value);
            const unit = computed(()=>modelValue.value.unit);

            const showUnit = ref(
                unit.value.ontology
                    ? !!unit.value.iri
                    : !!unit.value.value
            );

            const typeProps = computed(function(){
                const ret = getModelValue(
                    'type',
                    function(r, val){

                        r.type = val;
                    }
                );
                return ret;
            });

            return {
                valueProps, nameProps, updateAttr, keyMenu, keyElm, numTypes, /*updateType,*/
                dateValue, timeValue, updateUnit, valMenu, valElm,
                valType, updateNameOnto, selectOptions, nameType, updateOntologyAc, ontologyAcValue,
                filterOntoValue, labelAdd, unitType, unitElm, unitMenu, unitProps,
                updateUnitOnto, typeDescriptions, addNewOption, confirmNewOption, 
                resetNewOptionInput, addNewOptionMode, newOptionInput, newOptionRef, deleteOption, ADD_OPTION_LABEL,
                showUnit, clearDateTime, resetUnit,
                getModelValue, not, types: metadataValueTypes, typeDesc, type, value,
                nameOnto, valOnto, updateValOnto, unitOntoProps, typeProps
            }
        }
    }
</script>
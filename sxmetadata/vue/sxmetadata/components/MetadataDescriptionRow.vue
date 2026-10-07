<template>
    <div class="flex grid-gap-05 items-center no-wrap">
        <div class="flex items-center grid-gap-05 justify-between full-width no-wrap">
            <div class="flex grid-gap-05">
                <slot name="start"></slot>

                 <!--  KEY ELELEMENTS -->
                 <div ref="key">
                    <component outlined :is="nameType" v-bind="nameProps" v-if="editTemplate || !inTemplate" dense class="key-field">
                        <template #append>

                            <q-btn icon="far fa-sliders-h" flat dense size="sm" @click="keyMenu=!keyMenu">
                                <q-tooltip>Key options</q-tooltip>
                            </q-btn>
                        </template>
                    </component>
                 </div>

                 <q-menu anchor="bottom right" self="top left" :offset="[-40, 0]" ref="keyMenuRef" v-model="keyMenu" no-parent-event :target="$refs.key || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle label="Use ontology"
                                    v-bind="nameUseOnto" :disable="readonly"
                                />
                            </q-item-section>
                        </q-item>
                        <q-item v-if="modelValue.name.ontology">
                            <q-item-section>
                                <ontology-autocomplete
                                    :model-value="nameOnto" @update:model-value="updateNameOnto"
                                    label="Select ontologies" all-btn dense :readonly="readonly"
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <!-- TYPE SELECT -->

                <q-select
                    v-if="editTemplate || !inTemplate" label="Type"
                    :options="types" dense style="width: 105px;" class="type-field"
                    v-bind="typeProps" outlined
                >
                    <q-tooltip>{{ typeDescriptions[modelValue.type] }}</q-tooltip>
                </q-select>

                <!-- VALUES -->

                <link-input :readonly="readonly" dense outlined v-if="type === 'Link'" v-bind="getModelValue('value.value')" />

                <q-input
                    v-else-if="type === 'Select' && addNewOptionMode" dense v-model="newOptionInput" outlined
                    label="Enter new option" autofocus class="val-input" @keydown.enter.prevent="confirmNewOption" @keydown.esc="resetNewOptionInput"
                >
                    <template #append>
                        <q-btn flat round icon="fa fa-check" size="xs" :disable="!newOptionInput.trim()" @click.stop="confirmNewOption"/>
                        <q-btn flat round icon="fa fa-times" size="xs" @click.stop="resetNewOptionInput"/>
                    </template>

                    <q-menu persistent no-parent-event :model-value="true" no-focus no-refocus>
                        <q-list dense>
                            <q-item disable>
                                <q-item-section>
                                    <q-item-label>Current options:</q-item-label>
                                </q-item-section>
                            </q-item>
                            <q-item v-for="o in modelValue.value.options.slice(1)">
                                <q-item-section>
                                    <q-item-label>{{o}}</q-item-label>
                                </q-item-section>
                                <q-item-section side>
                                    <q-item-label>
                                        <q-btn @click="deleteOption(o)" dense size="xs" flat icon="fa fa-minus" />
                                    </q-item-label>
                                </q-item-section>
                            </q-item>
                        </q-list>
                    </q-menu>
                </q-input>

                <component v-else :is="valType" dense label-slot v-bind="valueProps" class="val-input" outlined>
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
                            <q-item-section side v-if="scope.opt !== ADD_OPTION_LABEL && (editTemplate || !inTemplate)">
                                <q-btn flat round icon="fa fa-minus" size="xs" @click.stop="deleteOption(scope.opt)"/>
                            </q-item-section>
                        </q-item>
                    </template>
                    <q-menu v-if="type=='Date'">
                        <div class="flex">
                            <q-date :readonly="readonly" v-model="dateValue"></q-date>
                            <q-time :readonly="readonly" v-model="timeValue"></q-time>
                        </div>
                        <div class="row justify-end q-pa-sm">
                            <q-btn :disable="readonly" flat size="sm" @click="clearDateTime">Clear</q-btn>
                        </div>
                    </q-menu>
                    <template #append v-if="editTemplate || !inTemplate">
                        <q-btn ref="valueOpt" icon="far fa-sliders-h" size="sm" flat dense @click.stop="valMenu=!valMenu">
                            <q-tooltip>Value options</q-tooltip>
                        </q-btn>
                    </template>
                </component>

                 <q-menu v-model="valMenu" no-parent-event :target="$refs.valueOpt?.$el || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle label="Required"
                                    :disable="readonly" v-bind="getModelValue('value.required')"
                                ></q-toggle>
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
                                    <q-input
                                        label=Min
                                        v-bind="getModelValue('value.min')"
                                        class="col" type="number"
                                        :readonly="readonly || !edit"
                                    />
                                    <q-input
                                        label=Max
                                        v-bind="getModelValue('value.max')"
                                        class="col" type="number"
                                        :readonly="readonly || !edit"
                                    />
                                </div>
                            </q-item-section>
                        </q-item>
                        <q-item v-if="type == 'Ontology'">
                            <q-item-section>
                                <ontology-autocomplete
                                    :model-value="valOnto" @update:model-value="updateValOnto"
                                    label="Select ontologies" all-btn :readonly="readonly || !edit"
                                />
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>

                <div v-if="numTypes.has(type) && (editTemplate || !inTemplate)">
                    <component outlined v-show="showUnit" :is="unitType" v-bind="unitProps" :readonly="readonly" dense >
                            <template #append>
                                <q-btn ref="unit" icon="far fa-sliders-h" flat dense size="sm" @click="unitMenu=!unitMenu">
                                    <q-tooltip>Unit options</q-tooltip>
                                </q-btn>
                                <q-btn icon="fa fa-times" flat dense size="sm" @click="resetUnit" class="q-ml-xs" v-if="!readonly">
                                    <q-tooltip>Remove unit</q-tooltip>
                                </q-btn>
                            </template>
                    </component>
                    <q-btn
                        v-if="!showUnit && !readonly" dense rounded @click="showUnit = true" label="Add unit" icon="fa fa-plus"
                        size="xs" style="text-transform: none; margin-top: 12px;" text-color="secondary"
                    />
                </div>

                <q-menu v-model="unitMenu" no-parent-event :target="$refs.unit?.$el || false">
                    <q-list>
                        <q-item>
                            <q-item-section>
                                <q-toggle :disable="readonly" v-bind="unitOntoProps">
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

</style>

<script>
    import {ref, toRefs, watch, computed, nextTick, reactive, useTemplateRef} from "vue";
    import { date, QSelect, QInput, debounce, Notify } from 'quasar';
    import OntologySelect from "@screenx/ontology/components/OntologySelect.vue";
    import OntologyAutocomplete from "@screenx/ontology/components/OntologyAutocomplete.vue";
    import LinkInput from "./LinkInput.vue";
    import {metadataValueTypes, typeDescriptions} from "./utils.js";
    //import SXObjectInput from "./SXObjectInput.vue";

    export default  {
        components: {LinkInput, OntologySelect, OntologyAutocomplete, /*SXObjectInput*/},
        props: {
            errors: Object,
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
        },
        emits: ["update:modelValue"],
        setup(props, {emit}){
            // const {name, type, value, unit, errors, readonly, edit, notInTemplate} = toRefs(props);
            const {readonly, edit, modelValue, errors, editTemplate} = toRefs(props);
            const numTypes = new Set(["Integer", "Float"]);
            const nameOnto = ref([...modelValue.value.name.ontologies || []]);
            const valOnto = ref([...modelValue.value.value.ontologies || []]);

            const name = computed(()=>modelValue.value.name);
            const type = computed(()=>modelValue.value.type);
            const typeDesc = computed(()=>typeDescriptions[type.value]);
            const value = computed(()=>modelValue.value.value);
            const unit = computed(()=>modelValue.value.unit || {value: null, ontology: false});
            const inTemplate = computed(()=>modelValue.value._meta.inTemplate);


            const ADD_OPTION_LABEL = "Add new option";

            function updateNameOnto(val){
                nameOnto.value = val;
                modelValue.value.name.ontologies = val.map(k=>k.value);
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

            const selectOptions = computed(function(){
                const userOptions = value.value.options.filter(v=>v.trim());
                const ret = [];
                if(editTemplate.value || !inTemplate.value){
                    ret.push(ADD_OPTION_LABEL);
                }
                ret.push(...userOptions);
                return ret;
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
                const ret = getModelValue(
                    "value.value",
                    function(v, val){
                        if(type.value == "Select" && val == ADD_OPTION_LABEL){
                            addNewOptionMode.value = true;
                            newOptionInput.value = "";
                        }
                        else{
                            if(type.value == "Ontology"){
                                val = filterOntoValue(val);
                            }
                            v.value.value = val;
                        }
                    }
                );
                labelAdd.value = "";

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
                    ret.options = selectOptions.value;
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
                        "True",
                        "False"
                    ];
                    setCustomClearAble(ret);
                }

                if(errors.value?.value){
                    ret.error = true;
                    ret.errorMessage = errors.value.value;
                }
                if(readonly.value){
                    ret.readonly = true;
                }
                return ret;
            });

            const addNewOptionMode = ref(false);
            const newOptionInput = ref("");

            function setCustomClearAble(ret) {
                ret.clearable = true;
            }

            function resetNewOptionInput() {
                addNewOptionMode.value = false;
                newOptionInput.value = "";
            }

            function confirmNewOption(){
                const v = newOptionInput.value.trim();
                if(!v) return;

                if(!modelValue.value.value.options.includes(v)){
                    modelValue.value.value.options.push(v);
                }
                else{
                    Notify.create({
                        type: "info",
                        message: `Option '${v}' is already present`,
                    })
                }
                newOptionInput.value = "";

            }

            function deleteOption(opt) {
                const newOptions = value.value.options.filter(o => o !== opt);
                modelValue.value.value.options = newOptions;
            }

            function getModelValue(key, value=null, db=false){
                const mv = computed({
                    get(){
                        let v = modelValue.value;
                        for(const k of key.split(".")){
                            v = v[k];
                        }
                        return v
                    },
                });

                function umv(val){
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
                    }
                }

                const umvf = db ? debounce(umv) : umv;
                return reactive({
                    modelValue: mv,
                    "onUpdate:modelValue": umvf
                });
            }

            const nameUseOnto = getModelValue(
                "name.ontology",
                function(v, val){
                    v.name.value = val ? [] : "";
                    v.name.ontology = val;
                }
            );

            const kmr = useTemplateRef("keyMenuRef");
            watch(nameUseOnto, function(){
                if(kmr.value){
                    kmr.value.hide();
                    kmr.value.show();
                }
            })

            const nameProps = computed(function(){
                let label = "Key";
                const res = {
                    readonly: readonly.value,
                    allowDropdown: false,
                    ...getModelValue(
                        "name.value",
                        function(v, val){
                            if(name.value.ontology){
                                val = filterOntoValue(val);
                            }
                            v.name.value = val;
                        },
                        true
                    ),
                };
                if(modelValue.value.name.ontology){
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

                if(errors.value?.name){
                    res.error = true;
                    res.errorMessage = errors.value.name;
                }
                return res;
            })

            const unitOntoVal = ref([]);
            if(unit.value.ontology){
                unitOntoVal.value = [{
                    value: unit.value.iri, label: unit.value.label, ontology: "uo"
                }];
            }


            const unitProps = computed(function(){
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
                    res.ontology = ["uo"];
                    res.service = "ols";
                    res.maxValues = 1;
                    res.allowDropdown = false;
                } else {
                    res = getModelValue("unit.value")
                }

                res.label = "Unit";
                return res;
            });

            const keyMenu = ref(false);
            const unitMenu = ref(false);

            const dateValue = ref(null);
            const timeValue = ref("00:00");

            watch([dateValue, timeValue], debounce(()=>{
                if (dateValue.value && timeValue.value) {
                    value.value.value = `${dateValue.value} ${timeValue.value}`;
                } else {
                    value.value.value = `${dateValue.value} ${timeValue.value}`;
                }
            }));

            const valMenu = ref(false);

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

            function clearDateTime() {
                dateValue.value = "";
                timeValue.value = "";
            }

            function resetUnit() {
                showUnit.value = false;
                modelValue.value.unit = {ontology: false, value: null}
            }

            const showUnit = ref(
                unit.value.ontology
                    ? !!unit.value.iri
                    : !!unit.value.value
            );

            const type2default = {
                "Ontology": Array,
                "Link": Object,
            }

            const typeProps = computed(function(){
                const ret = getModelValue(
                    'type',
                    function(r, val){
                        modelValue.value.value.value = new (type2default[val] || String)()
                        r.type = val;
                    }
                );
                return {...ret, readonly: readonly.value};
            });

            return {
                valueProps, nameProps, keyMenu, numTypes,
                dateValue, timeValue, valMenu,
                valType, updateNameOnto, selectOptions, nameType,
                labelAdd, unitType, unitMenu, unitProps,
                typeDescriptions, confirmNewOption,
                resetNewOptionInput, addNewOptionMode, newOptionInput, deleteOption, ADD_OPTION_LABEL,
                showUnit, clearDateTime, resetUnit,
                getModelValue, nameUseOnto, types: metadataValueTypes, typeDesc, type, value,
                nameOnto, valOnto, updateValOnto, unitOntoProps, typeProps, inTemplate,
            }
        }
    }
</script>

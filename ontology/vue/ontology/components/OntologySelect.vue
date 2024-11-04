<template>
    <div v-if="modelValue.constructor === Array">
        <input type="hidden" :name="name" :value="value">
        <q-select
            ref="select"
            v-bind="$attrs"
            multiple
            :use-input="useInput"
            :options="options"
            :model-value="modelValue || []"
            :options-html="true"
            :max-values="maxValues || undefined"
            option-label="highlightLabel"
            options-selected-class="text-accent"
            :required="required && modelValue.length == 0"
            @filter="filterFn"
            @update:model-value="updateModelValue"
            class="ontology-select"
            @popup-hide="onPopupHide"
            :readonly="readonly"
        >
            <template #prepend>
                <q-btn-dropdown
                    split color="primary" size="md" icon="fas fa-sitemap "
                    v-bind="treeBtnCfg" ref="treeBtn"
                >
                    <template #label>
                        <q-tooltip>Show ontology tree</q-tooltip>
                    </template>
                    <q-list>
                        <q-item v-if="required" clickable :class="{'text-positive': na}" @click="na=!na" v-close-popup>
                            <q-item-section>
                                Not applicable
                            </q-item-section>
                        </q-item>
                        <q-item
                            clickable
                            :disable="na || (maxValues > 0 && modelValue.length >= maxValues)"
                            @click="customDialog=true"
                            v-close-popup
                        >
                            <q-item-section>
                                Custom value
                            </q-item-section>
                        </q-item>
                    </q-list>
                </q-btn-dropdown>
            </template>

            <template #label v-if="$slots.label">
                <slot name="label"></slot>
            </template>

            <template #append>
                <span class="text-accent" style="font-size: 0.7em;" v-if="overflow">+ {{overflow}}</span>
                <slot name="append"></slot>
            </template>

            <template #after>
                <slot name="after"></slot>
            </template>

            <template #selected-item="{opt, index, removeAtIndex}">
                <!-- <q-chip
                    @click.prevent.stop="chipClick($event, opt)" dense
                    :clickable="!na && opt !== customEdit"
                    :removable="!readonly" @remove="na ? na=!na : removeAtIndex(index)"
                > -->
                <q-chip
                    dense @remove="na ? na=!na : removeAtIndex(index)"
                    v-bind="chipCfg(opt)" :removable="!readonly"
                >
                    <a
                        class="ellipsis chip-a" @click.stop="$emit('click', $event)" target="_blank" :href="serviceTermHref(opt)"
                        v-if="service && !opt.custom && opt.value !== false">
                        {{opt.label}}
                        <q-tooltip v-if="opt.label.length > 20">{{opt.label}}</q-tooltip>
                    </a>
                    <div class="ellipsis" v-else>
                        <span v-if="opt.custom">
                            *
                            <q-tooltip>Custom value</q-tooltip>
                        </span>
                        {{opt.label}}
                        <q-tooltip v-if="opt.label.length > 20">{{opt.label}}</q-tooltip>
                    </div>
                </q-chip>
            </template>

            <template #option="{itemProps, label, opt}">
                <q-item v-bind="itemProps">
                    <q-item-section>
                        <div v-html="opt.longLabel || label"></div>
                    </q-item-section>
                    <q-item-section side top class="q-gutter-y-xs">
                        <q-badge color="primary" v-if="opt.count">{{opt.count}}x</q-badge>
                        <q-badge color="accent" v-if="opt.ontology">{{opt.ontology}}</q-badge>
                        <q-badge color="secondary" v-if="opt.obo_id">{{opt.obo_id}}</q-badge>
                    </q-item-section>
                </q-item>
                
            </template>
           
        </q-select>

        <q-dialog v-model="customDialog">
            <q-card class="customCard">
                <q-card-section>
                    <q-input
                    v-model="customValue" :label="`${customEdit ? 'Edit' : 'Enter'} custom value`"
                    @keydown.enter="confirmCustom" autofocus
                ></q-input>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn flat color="negative" label="Cancel" @click="customDialog=false"></q-btn>
                    <q-btn flat color="positive" label="Confirm" @click="confirmCustom"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>

        <ontology-tree-dialog
            full-height full-width ref="treeDialog" :readonly="readonly"
            v-model="showDialog" v-if="!service"
            :max-values="maxValues" :values="modelValue || []"
            @hide="treeHide"
            @show="onShow" v-model:tree="tree" v-model:selectedKey="selectedKey" v-model:ticked="ticked"
            @update:ticked="updateTicked" :ontology="activeOntology" :subset="subset" :tick="true"
        >
            <template #header>
                {{$attrs.label || name}}: {{ontologyLabel || activeOntology.toUpperCase().replace("_", " ")}}
            </template>

            <template #selected>
                <div class="tree-selected">
                    <div :key="v.value" v-for="(v, idx) in modelValue">
                        <q-chip
                            v-if="!v.custom"
                            :removable="!readonly"
                            clickable
                            @click="getTree(v.value)"
                            @remove="chipRemove(idx)"
                        >{{v.label}}</q-chip>
                    </div>
                </div>
            </template>
        </ontology-tree-dialog>

        <q-menu no-parent-event :target="treeBtn" v-model="ontologySelectMenu" v-if="ontology.constructor === Array && ontology.length > 1">
            <q-list v-if="service">
                <q-item tag="a" target="_blank" v-for="o in ontology" :href="serviceOntologyHref(o, subset)">
                        <q-item-section>
                            {{ontologyLabels.get(o).title || o}}
                        </q-item-section>
                </q-item>
            </q-list>
            <q-list v-else>
                <q-item clickable v-for="o in ontology" @click="activeOntology=o; showDialog=true;" v-close-popup>
                        <q-item-section>
                            {{ontologyLabels.get(o) || o}}
                        </q-item-section>
                </q-item>
            </q-list>
        </q-menu>
    </div>
</template>

<style>
    .highlight{
        color: var(--q-positive);
    }
</style>

<style scoped>

    .tree-selected{
        top: 50px;
        position: sticky;   
    }

    .customCard{
        min-width: 300px;
    }

    .ontology-select .q-chip{
        max-width: 250px;
    }

    .ontology-select .chip-a{
        text-decoration: none;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs, computed} from "vue";
    import {Notify} from "quasar";

    import OntologyTreeDialog from "./OntologyTreeDialog";
    import {ontologySearch, ontologyLabels, serviceOntologyHref, serviceTermHref} from "./composables";

    const valueKeys = new Set(["value", "label", "custom", "ontology"]);

    export default {
        props: {
            ontology: [Array, String],
            ontologyLabel: String,
            subset: [Array, String],
            modelValue: {},
            "onUpdate:modelValue": Function,
            name: String,
            required: {
                type: Boolean,
                default: false,
            },
            maxValues: {
                type: Number,
                default: 0,
            },
            defaultValues: Array,
            namePrefix: String,
            /*
                suggest ontology terms when seasrch filed is empty
                function(name){
                    return [
                        {
                            value: iri,
                            label,
                            highlightLabel,
                            count,
                        }
                    ]
                }
            */
            suggestion: Function,
            readonly: {
                type: Boolean,
                default: false,
            },
            service: String,
        },
        components: {
            OntologyTreeDialog,
        },
        data(){
            return {
                valueBackup: null,
                // na: false,
                // customDialog: false,
                // customValue: "",
                // customEdit: null,
                // tree: null,
                // ticked: [],
                // selectedKey: null,
                // treeLoading: false,
            }  
        },
        setup(props){
            const {
                ontology, subset, maxValues, modelValue, defaultValues,
                name, namePrefix, suggestion, "onUpdate:modelValue": umv,
                readonly, service
            } = toRefs(props);

            const activeOntology = ref(ontology.value.constructor === String ? ontology.value : ontology.value[0]);
            const ontologySelectMenu = ref(false);

            const na = ref(false);
            const treeLoading = ref(false);
            const treeBtn = ref(false);
            const customEdit = ref(null);
            const customDialog = ref(false);
            const customValue = ref("");

            const searchName = computed(function(){
                let ret = name.value;
                if(namePrefix.value){
                    ret = ret.replace(new RegExp(`^${namePrefix.value}`), "");
                }
                return ret;
            });

            const {
                options, filterFn: _filterFn, getNode, getTree: _getTree, overflow
            } = ontologySearch(ontology, activeOntology, subset, null, defaultValues, searchName, suggestion, service);

            function filterFn(val, update, abort){
                if(maxValues.value && modelValue.value.length >= maxValues.value){
                    abort(); 
                    return;
                }
                return _filterFn(val, update, abort);
            }

            const updateModelValue = computed(function(){
                return umv.value;
            });

            if(modelValue.value.constructor === String){
                let nv = [];
                try{
                    nv = JSON.parse(modelValue.value);
                }
                catch(e){
                    console.warn(`Failed to load ontology select value: ${modelValue.value}`)
                }
                updateModelValue.value(nv);
            }

            const tree = ref(null);
            const ticked = ref([]);
            const selectedKey = ref(null);
            const treeDialog = ref(null);

            function treeHide(){
                // this.tree.splice(0);
                tree.value = null;
                // await this.$nextTick();
                // this.tree = null;
                ticked.value = [];
                selectedKey.value = null;
            }

            const showDialog = ref(false);

            async function getTree(node_id=null){
                treeLoading.value = true;
                if(node_id){
                    tree.value = await _getTree(node_id, activeOntology.value);
                    selectedKey.value = node_id;
                    treeDialog.value.scrollToSelectedNode();
                }
                else{
                    tree.value = await getNode();
                }
                treeLoading.value = false;
                showDialog.value = true;

            }

            function chipClick(opt){
                if(opt.custom){
                    customEdit.value = opt;
                    customValue.value = opt.label;
                    customDialog.value = true;
                }
                else{
                    getTree(opt.value);
                }
            }

            const treeBtnCfg = computed(function(){
                const res = {
                    diableMainBtn: na.value,
                    disableDropdown: readonly.value,
                }
                let ont = ontology.value;
                if(ont.constructor === Array && ont.length == 1){
                    ont = ont[0];
                }
                if(ont.constructor == String){
                    if(service.value){
                        res.type = "a";
                        res.href = serviceOntologyHref(ont, subset.value);
                        res.target = "_blank";
                    }
                    else{
                        res.onClick = function(evt){
                            evt.stopImmediatePropagation();
                            getTree();
                        };
                        res.loading = treeLoading.value;
                    }
                }
                else{
                    res.onClick = function(){
                        if(ont.constructor === Array && ont.length == 0){
                            Notify.create({
                                message: "Select some ontologies first",
                                type: "info",
                            });
                        }
                        ontologySelectMenu.value = true;
                    }
                }
                return res;
            });

            function chipCfg(opt){
                if(!service.value || opt.custom){
                    return {
                        onClick(evt){
                            evt.preventDefault();
                            evt.stopImmediatePropagation();
                            chipClick(opt);
                        },
                        clickable: !na.value && opt !== customEdit.value,
                    }
                }
                return {};
            };

            // function serviceTermHref(opt){
            //     const service = ontologyLabels.get(opt.ontology)?.service;
            //     switch(service){
            //         case "ols":
            //             const iri = encodeURIComponent(encodeURIComponent(opt.value));
            //             return `https://www.ebi.ac.uk/ols4/ontologies/${opt.ontology || activeOntology.value}/classes/${iri}`;
            //         case "cellosaurus":
            //             return opt.value;
            //     }
            // }

            return {
                select: ref(null),
                treeComponent: ref(null),
                showDialog, na, treeLoading, activeOntology,
                options, filterFn, getNode, treeDialog,
                overflow, updateModelValue,
                tree, ticked, selectedKey, treeHide,
                treeBtnCfg, serviceTermHref, chipCfg, ontologySelectMenu, treeBtn,
                serviceOntologyHref, customDialog, customValue, customEdit,
                ontologyLabels, getTree
            }
        },
        computed:{
            // updateModelValue(){
            //     return this["onUpdate:modelValue"];
            // },
            value(){
                if(this.na){
                    return JSON.stringify(false);
                }
                if(this.modelValue && this.modelValue.constructor === Array){
                    const res = [];
                    for(const val of this.modelValue){
                        const resObj = {};
                        for(const key of Object.keys(val)){
                            if(valueKeys.has(key)){
                                resObj[key] = val[key];
                            }
                        }
                        res.push(resObj);
                    }
                    return JSON.stringify(res);
                }
                else{
                    return this.modelValue;
                }
            },
            useInput(){
                let res;
                if(this.na || !this.ontology){
                    res = false;
                }
                else if(this.maxValues){
                    res = this.modelValue.length < this.maxValues;
                }
                else{
                    res = true;
                }

                if(this.select && !res){
                    this.select.hidePopup();
                }
                return res;
            },
        },
        methods: {
            async updateTicked(target){
                const tset = new Set(target);
                const res = [];
                // const add = [];
                for(const v of this.modelValue){
                    if(tset.has(v.value) || v.custom){
                        res.push(v);
                        tset.delete(v.value);
                    }
                }
                if(tset.size){
                    const promises = [], iris = [...tset];
                    for(const nid of iris){
                        promises.push(axios.get(`/ontology/${this.activeOntology}/term`, {
                            params: {
                                node_id: nid,
                            }
                        }));
                    }
                    const new_vals = await Promise.all(promises);
                    let i = 0;
                    for(const nv of new_vals){
                        res.push({
                            value: iris[i],
                            label: nv.data.label,
                        });
                        i++;
                    }
                }
                this.updateModelValue(res);
            },
            onShow(){
                const res = [];
                for(const v of this.modelValue){
                    if(!v.custom){
                        res.push(v.value);
                    }
                }
                this.ticked = res;
            },
            confirmCustom(){
                if(!this.customValue.trim()){
                    return;
                }
                if(this.customEdit){
                    this.customEdit.label = this.customValue;
                }
                else{
                    const val = [...this.modelValue];
                    val.push({
                        value: null,
                        label: this.customValue,
                        custom: true,
                    });
                    this.updateModelValue(val);
                }   
                this.customDialog = false;
            },
            // async getTree(node_id=null){
            //     this.treeLoading = true;
            //     if(node_id){
            //         this.tree = await this.getOntoTree(node_id, activeOntology.value);
            //         this.selectedKey = node_id;
            //         this.treeDialog.scrollToSelectedNode();
            //     }
            //     else{
            //         this.tree = await this.getNode();
            //     }
            //     this.treeLoading = false;
            //     this.showDialog = true;

            // },
            async loadNode({node, done}){
                done(await this.getNode(node.node_id));
            },
            async chipRemove(idx){
                const val = [...this.modelValue];
                val.splice(idx, 1);
                this.updateModelValue(val);
                await this.$nextTick();
                this.onShow();
            },
            onPopupHide(){
                this.overflow = 0;
            },
        },
        watch: {
            na(val){
                if(val){
                    this.valueBackup = this.modelValue;
                    this.updateModelValue([{
                        label: "Not applicable",
                        value: false,
                    }]);
                }
                else{
                    this.updateModelValue(this.valueBackup || []);
                }
            },
            customDialog(val){
                if(!val){
                    this.customValue = "";
                    this.customEdit = null;
                }
            },
            async selectedKey(val){
                if(val){
                    const res = await axios.get(`/ontology/${this.activeOntology}/term`, {
                        params: {
                            node_id: val,
                        }
                    });

                    this.term = res.data;
                }
            },
        },
        mounted(){
            if(this.modelValue === false){
                this.na = true;
            }
            else if(this.modelValue && this.modelValue.constructor === String){
                const pmv = JSON.parse(this.modelValue);
                if(pmv.constructor === Array){
                    this.updateModelValue(pmv);
                }
            }
        }
    }
</script>
<template>
    <div v-if="modelValue.constructor === Array">
        <input type="hidden" :name="name" :value="value">
        <q-select
            ref="select"
            v-bind="$attrs"
            multiple
            :use-input="useInput"
            :options="options"
            :option-value="item => (item === null ? null : `${item.value} ${item.label}`)"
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
                <q-btn v-if="!allowCustom" padding="sm" color="blue-4" size="xs" icon="fas fa-sitemap" :loading="treeLoading" :disable="na" @click.stop="getTree()">
                    <q-tooltip>Show ontology tree</q-tooltip>
                </q-btn>
                <q-btn-dropdown v-else
                    @click.stop split padding="sm" color="blue-4" size="xs" icon="fas fa-sitemap" @click="getTree()"
                    :loading="treeLoading" :disable-main-btn="na" :disable-dropdown="readonly">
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
                            :disable="na || (maxValues && modelValue.length >= maxValues)"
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

            <template #append>
                <slot name="append">
                    <span class="text-accent" style="font-size: 0.7em;" v-if="overflow">+ {{overflow}}</span>
                </slot>
            </template>

            <template #selected-item="{opt, index, removeAtIndex}">
                <q-chip
                    @click.prevent.stop="chipClick($event, opt)" dense
                    :clickable="!na && opt !== customEdit"
                    :removable="!readonly" @remove="na ? na=!na : removeAtIndex(index)"
                >
                    <div class="ellipsis">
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
                        <div v-html="label"></div>
                    </q-item-section>
                    <q-item-section side v-if="opt.count" class="text-bold">{{opt.count}}x</q-item-section>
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
            v-model="showDialog"
            :max-values="maxValues" :values="modelValue || []"
            @hide="treeHide"
            @show="onShow" v-model:tree="tree" v-model:selectedKey="selectedKey" v-model:ticked="ticked"
            @update:ticked="updateTicked" :ontology="ontology" :subset="subset" :tick="true"
        >
            <template #header>
                {{$attrs.label || name}}: {{ontologyLabel || ontology.toUpperCase().replace("_", " ")}}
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
</style>

<script>
    import axios from "axios";
    import {ref, toRefs, computed} from "vue";

    import OntologyTreeDialog from "./OntologyTreeDialog.vue";
    import {ontologySearch} from "./composables.js";

    const valueKeys = new Set(["value", "label", "custom"]);

    export default {
        props: {
            ontology: String,
            ontologyLabel: String,
            subset: String,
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
                suggest ontology terms when search field is empty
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
            allowCustom: {
                type: Boolean,
                default: true,
            },
        },
        components: {
            OntologyTreeDialog,
        },
        data(){
            return {
                valueBackup: null,
                na: false,
                customDialog: false,
                customValue: "",
                customEdit: null,
                // tree: null,
                // ticked: [],
                // selectedKey: null,
                treeLoading: false,
            }  
        },
        setup(props){
            const {ontology, subset, maxValues, modelValue, defaultValues, name, namePrefix, suggestion, "onUpdate:modelValue": umv} = toRefs(props);
            const searchName = computed(function(){
                let ret = name.value;
                if(namePrefix.value){
                    ret = ret.replace(new RegExp(`^${namePrefix.value}`), "");
                }
                return ret;
            });

            const {
                options, filterFn: _filterFn, getNode, getTree, overflow
            } = ontologySearch(ontology, subset, null, defaultValues, searchName, suggestion);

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

            const tree = ref(null)
            const ticked = ref([])
            const selectedKey = ref(null)

            function treeHide(){
                // this.tree.splice(0);
                tree.value = null;
                // await this.$nextTick();
                // this.tree = null;
                ticked.value = [];
                selectedKey.value = null;
            }

            const showDialog = ref(false);

            return {
                select: ref(null),
                treeComponent: ref(null),
                showDialog,
                options, filterFn, getNode, treeDialog: ref(null),
                getOntoTree: getTree, overflow, updateModelValue,
                tree, ticked, selectedKey, treeHide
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
            }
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
                        promises.push(axios.get(`/ontology/${this.ontology}/term`, {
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
            chipClick(evt, opt){
                if(opt.custom){
                    this.customEdit = opt;
                    this.customValue = opt.label;
                    this.customDialog = true;
                }
                else{
                    this.getTree(opt.value);
                }
            },
            async getTree(node_id=null){
                this.treeLoading = true;
                if(node_id){
                    this.tree = await this.getOntoTree(node_id);
                    this.selectedKey = node_id;
                    this.treeDialog.scrollToSelectedNode();
                }
                else{
                    this.tree = await this.getNode();
                }
                this.treeLoading = false;
                this.showDialog = true;

            },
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
                    const res = await axios.get(`/ontology/${this.ontology}/term`, {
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

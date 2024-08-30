<template>
    <q-dialog @show="onShow">
        <q-card class="scroll">
            <dialog-header><slot name="header"></slot></dialog-header>
            <q-card-section horizontal class="justify-between">
                <q-card-section>
                    <q-select
                        class="tree-search" bg-color="white"
                        use-input rounded outlined dense
                        label="Search ontology"
                        :options="options"
                        @filter="filterFn"
                        v-model="treeSearch"
                        :options-html="true"
                        option-label="highlightLabel"
                        autofocus
                    >
                        <template #append>
                            <q-icon name="fa fa-search"></q-icon>
                        </template>
                    </q-select>
                    <q-tree
                        v-if="tree && tree.length"
                        ref="treeComponent"
                        :nodes="tree"
                        node-key="node_id"
                        label-key="name"
                        no-connectors
                        @lazy-load="loadNode"
                        :ticked="ticked"
                        @update:ticked="onUpdateTicked"
                        :icon="`img:${icon}`"
                        :tick-strategy="!tick || (maxValues && values.length >= maxValues) || readonly ? 'none' : 'strict'"
                        :selected="selectedKey"
                        @update:selected="onUpdateSelectedKey"
                        selected-color="accent"
                        no-selection-unset
                    ></q-tree>
                    <q-inner-loading :showing="tree === null" style="min-height: 500px">
                        <q-spinner size="xl" color="accent">
                        </q-spinner>
                        Loading ontology tree ...
                    </q-inner-loading>
                </q-card-section>
                <!-- <q-space></q-space> -->
                <q-card-section v-if="$slots.selected">
                    <slot name="selected">
                        
                    </slot>
                </q-card-section>
                <q-card-section class="bg-white term-detail" v-if="term">
                    <div class="term-detail-inner">
                        <div class="text-h6">{{term.label}}</div>
                        <div class="text-bold" v-if="term.nodeid" v-html="term.nodeid"></div>
                        <div v-if="term.synonyms.length">Synonyms: {{term.synonyms.join(', ')}}</div>
                        <template v-if="term.special">
                            <div :key="k" v-for="(v, k) in term.special">{{k}}: {{v}}</div>
                        </template>
                        <div v-if="term.definition" class="text-italic">{{term.definition}}</div>
                    </div>
                </q-card-section>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style scoped>
    .tree-search{
        max-width: 350px;
        position: sticky;
        top: 60px;
        z-index: 50;
    }

    .term-detail-inner{
        top: 50px;
        position: sticky;
    }

    .term-detail{
        width: 500px;
    }
</style>

<style>
    .highlight{
        color: var(--q-positive);
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import axios from "axios";
    
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import {urls} from "@screenx/core/utils";

    import {onotlogySearch} from "./composables";

    export default {
        props: {
            tick: {
                type: Boolean,
                default: false,
            },
            ticked: Array,
            "onUpdate:ticked": [Function, Array],
            tree: Array,
            "onUpdate:tree": Function,
            selectedKey: String,
            "onUpdate:selectedKey": Function,
            ontology: String,
            subset: String,
            maxValues: Number,
            values: Array,
            readonly: {
                type: Boolean,
                default: false,
            }
        },
        components: {
            DialogHeader,
        },
        setup(props){
            const treeComponent = ref(null);
            const {ontology, subset} = toRefs(props);
            const {options, filterFn, getNode, getTree, scrollToSelectedNode} = onotlogySearch(ontology, ontology, subset, treeComponent);

            return {options, filterFn, treeComponent, scrollToSelectedNode, getNode, getTree};
        },
        data(){
            return {
                treeSearch: null,
                term: null,
                icon: require("@screenx/core/assets/img/icons/caret-right.svg"),
            }
        },
        methods: {
            async loadNode({node, done}){
                done(await this.getNode(node.node_id, this.ontology));
            },
            async onShow(){
                if(!this.tree){
                    let tree;
                    if(this.selectedKey){
                        tree = await this.getTree(this.selectedKey); 
                    }
                    else{
                        tree = await this.getNode(null, this.ontology);
                    }
                    this.onUpdateTree(tree);
                    if(this.selectedKey){
                        this.scrollToSelectedNode();
                    }
                }
            }
        },
        computed: {
            onUpdateTicked(){
                return this["onUpdate:ticked"];
            },
            onUpdateSelectedKey(){
                return this["onUpdate:selectedKey"];
            },
            onUpdateTree(){
                return this["onUpdate:tree"];
            },
        },
        watch: {
            async selectedKey(val){
                if(val){
                    const res = await axios.get(
                        await urls("ontology:term", [this.ontology]),
                        {
                        params: {
                            node_id: val,
                        }
                    });

                    this.term = res.data;
                }
            },
            async treeSearch(val){
                if(val){
                    this.onUpdateSelectedKey(val.value);
                    const tree = await this.getTree(val.value); 
                    this.onUpdateTree(tree);
                    this.scrollToSelectedNode();
                    this.treeSearch = "";
                }
            }
        },
    }
</script>

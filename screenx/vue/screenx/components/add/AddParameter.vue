<template>
    <div class="cursor-pointer">
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Add {{label}}</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
                    <q-input v-model="fields.group.value" :label="fields.group.label" v-if="!fields.group.locked" />
                    <q-input v-model="fields.name.value" :label="fields.name.label" v-if="!fields.name.locked" />
                    <q-select v-model="fields.ontology.value" :label="fields.ontology.label" :options="ontologies"/>
                    <q-input :label="fields.label.label" v-if="!fields.label.readonly" v-model="fields.label.value" :readonly="fields.label.readonly" />
                    <q-tree v-if="tree"
                v-model:selected="fields.iri.value"
                ref="treeComponent"
                v-model:expanded="expanded"
                :nodes="tree"
                node-key="node_id"
                label-key="name"
                no-connectors
                @lazy-load="loadNode"
                ></q-tree>
                </q-card-section>

                <q-card-actions align="right" class="text-primary">
                  <q-btn flat label="Cancel" v-close-popup />
                  <q-btn flat label="Confirm" @click="returnObject()" v-close-popup />
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<script type="text/javascript">
import { ref, watch, onMounted, computed } from 'vue';
import axios from 'axios';
import {scroll} from "quasar";
const { getScrollTarget, setVerticalScrollPosition } = scroll;

function processNodes(nodes){
    for(const node of nodes){
        if(node.children === true){
            delete node.children;
            node.lazy = true;
        }
        else if(node.children && node.children.constructor === Array){
            processNodes(node.children);
        }
    }
    return nodes;
}

function nodesExpanded(nodes){
    const res = [];
    for(const node of nodes){
        if(node.opened){
            res.push(node.node_id);
        }
        if(node.children && node.children.constructor === Array){
            res.push(...nodesExpanded(node.children));
        }
    }
    return res;
}


export default {

    props: ["initialLabel"],

    setup(props, context) {
        const decapitalizeFirstLetter = (s, locale = navigator.language) => {
            const l = s.trim().replaceAll(" ", "_");
            const [ first, ...rest ] = l;
          return first.toLocaleLowerCase(locale) + rest.join('');
        };

        const label = ref(props.initialLabel);

        const allOntologies = ref(null);

        const fields = ref({
                group: {label: 'Group', },
                name: {label: 'Parameter name', },
                ontology: {label: 'Ontology', ontologies: {}},
                label: {label: 'Term', readonly: true},
                iri: {label: 'IRI', },
        });
        
        const cleanObject = (params) => {
            Object.keys(fields.value).forEach((field)=>{
                const value = field in params?params[field]:field=="ontology"?{}:"";
                fields.value[field] = {...fields.value[field], value: value, locked: Boolean(params[field])}
            });

            if (params.roots && Object.keys(params.roots).length !== 0) {
                fields.value.ontology.ontologies = {};
                for (const root of params.roots)
                {
                    if (!(root.ontology in fields.value.ontology.ontologies)) {
                        fields.value.ontology.ontologies[root.ontology] = {children: []}
                    }
                    fields.value.ontology.ontologies[root.ontology].children.push(root);
                }
            } else {
                if (fields.value.ontology.ontologies) {
                    delete fields.value.ontology.ontologies;
                }
            }
            fields.value.ontology.value = ontologies.value[0];
        };
        const prompt = ref(false);

        const returnObject = () => {
            context.emit('newItem', {label: fields.value.label.value, name: decapitalizeFirstLetter(fields.value.name.value), ontology: fields.value.ontology.value.value, iri: fields.value.iri.value, group: fields.value.group.value});
        };

        const tree = ref(null);
        const expanded =  ref([]);

        const reloadOntology = async () => {
            if (!('id' in fields.value.ontology.value)) {
                if (fields.value.ontology.value.children) {
                    tree.value = processNodes(fields.value.ontology.value.children);
                } else {
                    const res = (await axios.get(`/ontology/${fields.value.ontology.value.value}/node`)).data;
                    tree.value = processNodes(res.children);
                }
                expanded.value = [];
                fields.value.label.value = null;
                fields.value.iri.value = null;
                fields.value.label.readonly = true;
            } else if (fields.value.ontology.value.id == -1) {
                tree.value = null;
                expanded.value = [];
                fields.value.label.value = "";
                fields.value.iri.value = null;
                fields.value.label.readonly = false;
            } else {
                tree.value = null;
                expanded.value = [];
                fields.value.label.value = "NA";
                fields.value.iri.value = null;
                fields.value.label.readonly = true;
            }
        };

        const loadOntologies = async () => {
            const res = (await axios.get("/api/ontologies")).data;
            allOntologies.value = res;
            fields.value.ontology.value = allOntologies.value[0];
            reloadOntology();
        }

        const ontologies = computed(() => {
            if (fields.value.ontology.ontologies) {
                const ontologies = [];
                for (const ontology of allOntologies.value) {
                    if (ontology.value in fields.value.ontology.ontologies) {
                        const ontologyCopy = {...ontology};
                        if (fields.value.ontology.ontologies[ontology.value].children.length > 0) {
                            ontologyCopy.children = fields.value.ontology.ontologies[ontology.value].children;
                        }
                        ontologies.push(ontologyCopy);
                    }
                }
                ontologies.push({value: "_custom", name: "_custom", label: "Custom value", id: -1});
                ontologies.push({value: "_not_applicable", name: "_custom", label: "Not applicable", id: -2});
                return ontologies;

            } else {
                const ontologies = [...allOntologies.value,
                                    {value: "_custom", name: "_custom", label: "Custom value", id: -1},
                                    {value: "_not_applicable", name: "_custom", label: "Not applicable", id: -2}
                                    ];
                return ontologies;
            }
        });

        const reloadTerm = async () => {
            if(fields.value.iri.value){
                const res = (await axios.get(`/ontology/${fields.value.ontology.value.value}/term`, {
                    params: {
                        node_id: fields.value.iri.value,
                    }
                }))
                fields.value.label.value = res.data.label;
            }
            else{
                fields.value.label.value = null;
            }
        }

        const onto = () => {return fields.value.ontology.value;};
        const iri = () => {return fields.value.iri.value;};
        
        onMounted(loadOntologies);

        watch(onto, reloadOntology );
        watch(iri, reloadTerm );

        const value = computed(() => {
            return fields.value.label.value;
        });

        const showDialog = (params) => {
            prompt.value = true;
            cleanObject(params);
            label.value = params.label?params.label:props.initialLabel;
        };

        return {
            prompt,
            cleanObject,
            returnObject,
            fields,
            tree,
            expanded,
            ontologies,
            value,
            showDialog,
            label,
        }
    },
    emits: ['newItem'],
    async created(){
        
    },
    data(){
        return {
            filterValue: "",
            filterOptions: [],
        }
    },
    computed: {
        ontology(){
            return this.fields.ontology ? this.object.ontology.name : null;
        }
    },
    watch: {
        async ontActive(){
            const res = (await axios.get(`/ontology/${this.fields.ontology.value}/node`)).data;
            this.tree = processNodes(res.children);
            this.expanded = [];
            this.fields.label.value = null;
        },
        async filterValue(val){
            if(val){
                const res = (await axios.get(`/ontology/${this.fields.ontology.value}/tree`, {
                    params: {
                        node_id: val.value
                    }
                })).data;

                this.tree = processNodes(res.tree);
                this.expanded = nodesExpanded(res.tree);
                this.filterValue = "";

                this.$nextTick(()=>{
                    const tree = this.$refs.treeComponent;
                    // const node = tree.getNodeByKey(val.value);
                    const nodes = tree.$el.getElementsByClassName("q-tree__node-header-content");
                    for(const n of nodes){
                        const ele = n.children[0]
                        if(ele.innerText == val._label){
                            const target = getScrollTarget(ele);
                            setTimeout(()=>{
                                const offset = ele.getBoundingClientRect();
                                setVerticalScrollPosition(target, offset.y - window.innerHeight / 2, 100);
                                this.selected = val.value;
                            }, 400);
                        }
                    }
                });
            }
        },
        
    },
    methods: {
        async loadNode({key, done}){
            const res = (await axios.get(`/ontology/${this.fields.ontology.value.value}/node`, {
                params: {
                    node_id: key
                }
            })).data;
            done(processNodes(res.children));
        },
        async filter(val, update, abort){
            if (val.length < 1) {
              abort()
              return
            }
            const res = (await axios.get(`/ontology/${this.fields.ontology.value.value}/search`, {
                params: {
                    term: val
                }
            })).data;
            update(()=>{
                this.filterOptions = res.results.map(function(x){
                    return {label: x.name, value: x.iri, _label: x.label};
                });
            });
        },
        setModel(val){
            this.filterValue = val;
        }
    },
}


</script>

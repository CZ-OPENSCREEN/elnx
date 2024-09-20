<template>
    <q-splitter v-model="splitter" class="splitter">
        <template #before>
            <q-tree
                id="experiments-tree"
                class="fs-08 q-pr-sm overflow-400" :nodes="nodes" node-key="key"
                label-key="label" v-model:selected="selected" dense @lazy-load="lazyLoad"
                :icon="'fas fa-chevron-circle-right'" default-expand-all v-model:expanded="expanded"
            >
                <template #default-header="{node}">
                    <div class="flex justify-between items-center full-width q-pl-xs no-wrap grid-gap-05">
                        <div>
                            <div class="fs-07" v-if="node.name">
                                <span class="fw-600 q-mr-sm">{{node.pk}}</span>
                                {{node.name}} <q-badge v-if="node.status">{{ node.status._label }}</q-badge>
                            </div>
                            <div class="text-uppercase fw-600" v-else>
                                {{node.label}}
                            </div>
                        </div>
                    </div>
                </template>
            </q-tree>
        </template>
        
        <template #after v-if="sel">
            <div class="q-px-sm">
                <div class="flex justify-between items-center q-pa-sm bg-sx-light-black q-py-sm q-pl-md">
                    <a :href="sel.detail_url" class="text-sx-white fw-600 fs-08">{{sel.name}}</a>
                    
                    <q-btn v-if="sel.nodeType == 'experiment'" icon="fa fa-analytics" size="sm" text-color="sx-black" color="white" type="a" :href="analyzeUrl.replace('0000', sel.pk)">
                        <q-tooltip>Analyze</q-tooltip>
                    </q-btn>
                </div>
                <div class="bg-sx-light-gray q-py-sm q-px-md fw-400 fs-08 q-mt-xs text-italic" >{{sel.nodeType == 'experiment' ? sel.rationale : sel.description}}</div>
            </div>
        </template>
    </q-splitter>
</template>

<style>
    #experiments-tree .q-tree__node--selected{
        background-color: var(--sx-light-black) !important;
    }

    #experiments-tree .q-tree__node--selected .q-tree__node-header-content {
        color: white !important;
    }

    #experiments-tree .q-tree__node .q-icon{
        color: var(--sx-dark-green);
    }

    #experiments-tree .q-tree__node--selected .q-icon{
        color: white;
    }

    #experiments-tree .q-tree__node--selected .edited{
        color: var(--sx-light-gray);
    }

    #experiments-tree .q-tree__node-header{
        padding: 0.25rem;
        padding-left: 0.5rem;
        margin-top: 2px;
        background-color: var(--sx-light-gray);
    }

    #experiments-tree .q-tree__node{
        padding-bottom: 0px;
    }
</style>

<script>
    import {toRefs, ref, computed, nextTick} from "vue";
    import axios from "axios";

    import {hasKey, urls} from "@screenx/core/utils";

    export default {
        props: ["project", "cfg"],
        setup(props){
            const {project, cfg} = toRefs(props);
            const nodes = ref([]);

            const expanded = ref([]);
            const selected = ref(null);
            const splitter = ref(50);
            const exps = {};
            const sel = computed(function(){
                if(selected.value){
                    return exps[selected.value];
                }
                return null;
            });

            const nds = [];

            for(const p of project.value.children){
                p.nodeType = "project";
                // p.lazy = true;
                p.icon = "far fa-list-alt";
                p.children = [];
                p.key = `p${p.pk}`;
                p.label = `${p.pk}: ${p.name}`;
                exps[p.key] = p;
                getSubproject(p.pk).then(async function(exps){
                    p.children.push(...exps);
                    await nextTick();
                    expanded.value = [...expanded.value, p.key];
                });
                // setTimeout(function(){
                //     console.log("yo");
                // }, 1000);
                nds.push(p);
            }

            function expNodes(proj){
                const res = [];
                const stages = {};
                for(const e of proj.experiments){
                    e.nodeType = "experiment";
                    e.key = `e${e.pk}`;
                    e.label = `${e.pk}: ${e.name}`
                    if(e.multiassay){
                        e.icon = "far fa-vials";
                        e.children = [];
                        e.lazy = true;
                    }
                    else{
                        e.icon = "far fa-vial";
                    }
                    let stage;
                    exps[e.key] = e;
                    for(const p of e.parameters){
                        if(p.name == "stage"){
                            stage = p.label;
                            break;
                        }
                    }
                    if(stage){
                        if(!hasKey(stages, stage)){
                            const id = `p${proj.id}-${stage}`;
                            stages[stage] = {label: stage, children: [], key: id, selectable: false, nodeType: "stage"};
                            expanded.value.push(id);
                            res.push(stages[stage]);
                        }
                        stages[stage].children.push(e);
                    }
                    else{
                        res.push(e);
                    }
                }


                return res;/**/

            }

            const nodeTypeSort = {"project": 0, "experiment": 1, "stage": 2};

            function nodeSort(a, b){
                if(a.nodeType == b.nodeType){
                    return (a.created || a.label) < (b.created || b.label) ? -1 : 1;
                }
                else{
                    return nodeTypeSort[a.nodeType] - nodeTypeSort[b.nodeType];
                }

                /*if(a.pk && b.pk){
                    return a.created < b.created ? -1  : 1;
                }
                else if(!a.pk && !b.pk){
                    return a.label < b.label ? -1 : 1;
                }
                else{
                    return a.pk ? 1 : -1;
                }*/
            }

            function rcSort(nodes){
                nodes.sort(nodeSort);
                for(const n of nodes){
                    if(n.children){
                        rcSort(n.children);
                    }
                }
            }

            nds.push(...expNodes(project.value));
            // nds = expNodes(project.value);
            rcSort(nds);

            nodes.value = nds;


            const analyzeUrl = ref("");
            urls("experiments:analyze", ["0000"]).then(u=>{
                analyzeUrl.value = u;
            });

            async function getSubproject(id){
                const res = await axios.get(cfg.value.urls.getObjects, {
                    params: {
                        ids: [id],
                        include: ["experiments"],
                    }
                });

                return expNodes(res.data.results[0]);
            }

            async function getSubexperiments(id){
                const res = await axios.get(
                    await urls("experiments:get-mae", [id]),
                );
                const nodes = [];
                for(const h of res.data.hierarchy_child_set){
                    const e = h.child;
                    const node = {
                        ...e,
                        label: `${e.pk}: ${e.name}`,
                        key: `e${e.pk}`,
                        nodeType: "experiment",
                        icon: "far fa-vial",
                    };
                    exps[node.key] = node;
                    nodes.push(node);
                }
                return nodes;
            }

            async function lazyLoad({node, done}){
                // done(await getSubproject(node.pk));
                done(await getSubexperiments(node.pk));
            }
            return {
                nodes, expanded, selected, splitter, sel, analyzeUrl, lazyLoad,
                icon: require("@screenx/core/assets/img/icons/caret-right.svg"),
            }
        }
    }
</script>
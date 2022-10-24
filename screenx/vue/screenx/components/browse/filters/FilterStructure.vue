<template>
    <div>
        <div v-if="smiles" class="flex items-center justify-between">
            <div>
                <div>
                    <div>
                        {{type.label}}
                    </div>
                    <div v-if="type.value == 'SIM'">
                        {{similarity.min}} - {{similarity.max}}%
                    </div>
                </div>
            </div>
            <structure-component class="cursor-pointer" @click="sketcher=true" :style="style" :structure="smiles || 'c1ccccc1'"></structure-component>
        </div>
        <div v-else>
            <q-banner rounded class="q-my-sm bg-warning cursor-pointer" @click="sketcher=true">
                Structure not set
            </q-banner>
        </div>
        <q-dialog v-model="sketcher">
            <structure-sketcher :cfg="cfg" @structure-search="query" class="bg-white"></structure-sketcher>
        </q-dialog>
    </div>
</template>

<script>
    import {toRefs} from "vue";
    import {structureSearchOptions} from "../composables/filters";
    import StructureSketcher from "/src/screenx/components/StructureSketcher";
    import StructureComponent from "/src/screenx/components/StructureComponent";

    export default {
        components: {
            StructureSketcher,
            StructureComponent,
        },
        emits: ["eval", "updateFilter"],
        props: ["filter"],
        setup(props){
            const {filter} = toRefs(props);
            const value = filter.value.value;
            let stype;
            if(value && value.type){
                stype = value.type
            }

            const {type} = structureSearchOptions(stype);
            return {
                type
            };
        },
        data(){
            let smiles = "", similarity;
            if(this.filter.value){
                const val = this.filter.value;
                smiles = val.smiles || "";
                if(this.type.value == "SIM"){
                    similarity = {
                        min: val.min || 70,
                        max: val.max || 100,
                    }
                    this.$emit(
                        "updateFilter",
                        {
                            sortMap: this.similaritySortmap(this.filter),
                            sortable: true,
                        },
                        false
                    )
                }
            }

            return {
                sketcher: smiles == "",
                smiles,
                similarity,
            };
        },
        computed: {
            style(){
                if(this.smiles){
                    return "";
                }
                else{
                    return "opacity: 0.2;";
                }
            },
            cfg(){
                if(this.smiles){
                    return {
                        smiles: this.smiles,
                        type: this.type.value,
                        similarity: this.similarity,
                    }
                }
                else{
                    return {};
                }
            }
        },
        methods: {
            similaritySortmap(filter){
                const similarity = filter.data.similarity;
                const sortIds = Object.keys(similarity);
                sortIds.sort((a, b)=>{
                    return similarity[a] - similarity[b];
                });
                const sortMap = {};
                for(let i=0; i<sortIds.length; i++){
                    sortMap[sortIds[i]] = i;
                }
                return sortMap;
            },
            query(q){
                this.sketcher = false;
                this.smiles = q.smiles;
                this.similarity = q.similarity;
                this.type = q.type;

                const emit = {
                    smiles: this.smiles,
                    type: this.type.value,
                };
                let evalPost;
                if(this.type.value == "SIM"){
                    emit.min = this.similarity.min;
                    emit.max = this.similarity.max;

                    evalPost = (f)=>{
                        this.$emit("updateFilter", {
                            sortable: true,
                            sortMap: this.similaritySortmap(f),
                        })

                    }
                }
                else{
                    // emit.sort = false;
                    // this.$emit("updateFilter", {sortable: false});
                    evalPost = ()=>{
                        this.$emit("updateFilter", {
                            sortable: false,
                            sortMap: null,
                        })
                    };
                }
                this.$emit("eval", emit, evalPost);
            }
        }

    }
</script>
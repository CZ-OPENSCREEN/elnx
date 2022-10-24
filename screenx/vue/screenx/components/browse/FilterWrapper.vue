<template>
    <q-card class="q-ma-xs">
        <q-linear-progress :animation-speed="500" v-bind="progressCfg" color="accent" v-show="true"></q-linear-progress>
        <q-card-section>
            <div class="flex">
                <div class="sort-handle text-weight-bold flex grid-gap-05 items-center">
                    <div class="text-white q-px-xs rounded-borders" 
                        :class="[count > 0 ? 'bg-accent': count === 0 ? 'bg-negative' : 'bg-primary']">
                        <q-tooltip>Number of matched objects</q-tooltip>
                        {{ count }}
                    </div>
                    <div>{{ filter.label }}</div>
                </div>
                <div class="q-mr-sm">
                    <q-btn
                        dense
                        :icon="sortIcon"
                        class="q-mr-sm"
                        v-if="filter.sortable"
                        @click="sortClick"
                        :color="sortColor"
                        :text-color="sortTextColor"
                        :loading="sortLoading"
                    >
                    </q-btn>
                    <q-btn-toggle
                        dense
                        class="bool"
                        :options="bool"
                        v-model="boolVal"
                        toggle-color="primary"
                    ></q-btn-toggle>
                </div>
                
                <q-btn class="q-pa-sm" dense color="primary" size="sm" href="#" @click.prevent="$emit('removeFilter', filter.id)">
                    <q-icon name="fa fa-times"></q-icon>
                </q-btn>

            </div>
            <component
                @eval='evaluateFilter'
                @update-filter="updateFilter"
                :filter="filter"
                :is="filterComponent"
                v-bind="filter.filterProps || {}"
            ></component>
        </q-card-section>
    </q-card>
</template>

<style scoped>
    .sort-handle{
        cursor: move;
        flex-grow: 1;
    }
</style>

<script>
    import axios from "axios";
    import BitSet from 'bitset';
    import {ref, toRefs, watch} from "vue";

    import FilterStr from "./filters/FilterStr";
    import FilterNum from "./filters/FilterNum";
    import FilterDate from "./filters/FilterDate";
    import FilterSelect from "./filters/FilterSelect";
    import FilterStructure from "./filters/FilterStructure";
    import FilterId from "./filters/FilterId";
    import FilterBool from "./filters/FilterBool";
    import FilterTags from "./filters/FilterTags";

    let bfp;

    export default {
        components: {
            FilterNum,
            FilterStr,
            FilterDate,
            FilterSelect,
            FilterStructure,
            FilterId,
            FilterBool,
            FilterTags,
        },
        emits: ["removeFilter", "updateFilter", "addFilter", "sort"],
        props: {
            filter: Object,
            filterUrl: String,
            sortFilter: {},
            sortOrder: Boolean,
            ids2fp: Function,
        },
        setup(props, {emit}){
            const {filter} = toRefs(props);
            const sortLoading = ref(false);
            function sortClick(){
                if(!filter.value.sortMap){
                    sortLoading.value = true;
                    const unwatch = watch(()=>{
                        return filter.value.sortMap;
                    }, ()=>{
                        sortLoading.value = false;
                        unwatch();
                    });
                }
                emit("sort", filter.value);
            }
            return {
                sortClick, sortLoading,
            }
        },
        data(){
            const bool = [
                {label: "And", value: "and"},
                {label: "Or", value: "or"},
                {label: "Not", value: "andNot"},
            ];
            let ft = this.filter.type;
            if(this.filter.choices){
                ft = "select";
            }
            bfp = null;
            let count = "-";
            if(this.filter.bfp){
                bfp = new BitSet(this.filter.bfp);
                count = bfp.cardinality();
                this.$emit("updateFilter", this.filter, {bfp}, false);
            }

            return {
                filterComponent: `filter-${ft}`,
                bool,
                boolVal: this.filter.bool,
                bitsetObj: bfp,
                loading: false,
                count,
            }
        },
        watch: {
            boolVal(nu){
                if(bfp){
                    this.$emit("updateFilter", this.filter, {bool: nu});
                }
            },
        },
        methods: {
            async evaluateFilter(fval, post=null){
                this.loading = true;
                let res;
                if(fval){
                    if(this.filter.filter){
                        bfp = this.ids2fp(this.filter.filter(fval));
                    }
                    else{
                        res = await axios.get(this.filterUrl.replace("0000", this.filter.name), {
                            params: {
                                "params": JSON.stringify(fval)
                            }
                        });
                        bfp = new BitSet(res.data.bfp);
                    }
                    this.count = bfp.cardinality();
                }
                else{
                    bfp = null;
                    this.count = "-";
                }
                const update = {bfp, value: fval};
                if(res && res.data.data){
                    update.data = res.data.data;
                }
                const idf = this.filter.type == "id";
                this.$emit("updateFilter", this.filter, update, !idf);
                if(post){
                    post(this.filter);
                    if(idf && this.filter.sortMap){
                        this.$emit("sort", this.filter);
                    }
                    else{
                        this.$emit("updateFilter", this.filter, {});
                    }
                }
                this.loading = false;
            },
            updateFilter(update, refresh=true){
                this.$emit("updateFilter", this.filter, update, refresh);
            },
        },
        computed: {
            sortColor(){
                if(this.sortFilter === this.filter){
                    return "primary";
                }
                else{
                    return "white";
                }
            },
            sortTextColor(){
                if(this.sortFilter === this.filter){
                    return "white";
                }
                else{
                    return "black";
                }
            },
            sortIcon(){
                if(this.sortOrder && this.sortFilter === this.filter){
                    return "fa fa-sort-alpha-up";   
                }
                else{
                    return "fa fa-sort-alpha-down";
                }
            },
            progressCfg(){
                if(this.loading){
                    return {
                        indeterminate: true,
                    }
                }
                else{
                    return {
                        value: 0,
                    }
                }
            }
        },
        async mounted(){
            if(!this.filter.bfp){
                if(this.filter.value){
                    this.evaluateFilter(this.filter.value);
                }
                else{
                    this.$emit("addFilter");
                }
            }
        }
    }
    
</script>
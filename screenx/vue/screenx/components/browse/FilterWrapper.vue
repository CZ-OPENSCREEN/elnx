<template>
    <q-card class="sx-filter q-ma-xs">
        <q-linear-progress :animation-speed="500" v-bind="progressCfg" color="accent" v-show="loading"></q-linear-progress>
        <q-card-section class="q-pa-sm">
            <div class="sx-filter-top row q-py-sm q-pl-sm q-pr-sm bg-primary text-sx-white position-relative">
                <div class="sort-handle fw-500 flex grid-gap-05 items-center no-wrap" style="max-width: 100%" >
                    <div class="text-white flex justify-center q-px-xs fs-08 br-3 shadow-1" style="min-width: 1.25rem"
                        :class="[count > 0 ? 'bg-accent': count === 0 ? 'bg-negative' : 'bg-primary']">
                        <q-tooltip>Number of matched objects</q-tooltip>
                        {{ count }}
                    </div>
                    <div class="ellipsis col">{{ filter.label }}</div>
                    <div class="col-auto flex items-center no-wrap grid-gap-05">
                        <q-btn
                            dense
                            class="q-px-xs"
                            size="sm"
                            :icon="sortIcon"
                            v-if="filter.sortable"
                            @click="sortClick"
                            :color="sortColor"
                            :text-color="sortTextColor"
                            :loading="sortLoading"
                        >
                        </q-btn>
                        <q-btn-toggle
                            dense flat :options="bool"
                            size="xs"
                            v-model="boolVal" :toggle-text-color="bool2color[boolVal]"
                        >
                            <template #and>
                                <span class="q-px-xs fs-1 fw-600">∩</span>
                                <q-tooltip>AND</q-tooltip>
                            </template>
                            <template #or>
                                <span class="q-px-xs fs-1 fw-400">U</span>
                                <q-tooltip>OR</q-tooltip>
                            </template>
                            <template #not>
                                <span class="q-px-xs fs-1 fw-600">-</span>
                                <q-tooltip>NOT</q-tooltip>
                            </template>
                        </q-btn-toggle>
                        <!-- <q-btn-toggle
                            dense
                            color="sx-light-gray"
                            text-color="primary"
                            toggle-color="sx-dark-gray"
                            class="sx-bool"
                            :options="bool"
                            v-model="boolVal"
                        ></q-btn-toggle> -->
                        <q-btn class="q-pa-xs" dense color="sx-red" size="sm" href="#" @click.prevent="$emit('removeFilter', filter.id)">
                            <q-tooltip>Remove filter</q-tooltip>
                            <q-icon name="sym_o_close"></q-icon>
                        </q-btn>
                    </div>
                </div>


            </div>

            <component
                class="sx-filter-bottom"
                ref="filterRef"
                @eval='evaluateFilter'
                @update-filter="updateFilter"
                :filter="filter"
                :is="filterComponent"
                v-bind="filter.filterProps || {}"
                :cfg="cfg"
            ></component>
                <!-- :is="filterComponent" -->
        </q-card-section>
    </q-card>
</template>

<style>
    .sx-bool span.block{
        padding: 0rem 0.25rem;
    }
</style>

<style scoped>
    .sort-handle{
        cursor: move;
        flex-grow: 1;
    }

    .sx-filter{
        border-top: none;
        max-width: 100%;
        overflow: hidden;
    }
</style>

<script>
    import axios from "axios";
    import {Cookies} from "quasar";
    import BitSet from 'bitset';
    import {ref, toRefs, watch, computed, defineAsyncComponent} from "vue";
    import {hasKey, processGlobImport} from "../../utils.js";

    const hookFilters = processGlobImport(
        /\/packages\/(\w+)\/browse\/filters\/([a-zA-Z]+)\.vue/,
        import.meta.glob("/packages/*/browse/filters/*.vue")
    );
    let bfp;

    // const filters = processGlobImport(/\/packages\/(\w+)\/config\/imports\.js/, );

    export default {
        emits: ["removeFilter", "updateFilter", "addFilter", "sort"],
        props: {
            cfg: Object,
            filter: Object,
            sortFilter: {},
            sortOrder: Boolean,
            ids2fp: Function,
            // filterComponents: Object,
            filterTypes: Object,
            idsAll: {
                type: Boolean,
                default: false,
            }
        },
        setup(props, {emit}){
            const {filter, filterTypes, cfg} = toRefs(props);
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
            const type = filter.value.type;
            const filterComponent = computed(function(){
                return defineAsyncComponent(function(){
                    if(hasKey(cfg.value.hooks.filterType, type)){
                        const ft = cfg.value.hooks.filterType[type];
                        return hookFilters[ft.module][ft.component]()
                    }
                    return filterTypes.value[type]();
                });
            });

            const filterRef = ref(null);

            return {
                sortClick, sortLoading, filterComponent, filterRef, // filterComponents, // filterTypes: BROWSE_FILTER_TYPES
            }
        },
        data(){
            const bool = [
                {slot: "and", value: "and",},
                {slot: "or", value: "or",},
                {slot: "not", value: "andNot",},
            ];
            const bool2color = {
                "and": "accent",
                "or": "orange-7",
                "andNot": "red-7"
            }
            let filterType = this.filter.type;
            if(this.filter.choices){
                filterType = "select";
            }
            bfp = null;
            let count = "-";
            if(this.filter.bfp){
                bfp = new BitSet(this.filter.bfp);
                count = bfp.cardinality();
                this.$emit("updateFilter", this.filter, {bfp}, false);
            }

            return {
                // filterComponent: `filter-${ft}`,
                filterType,
                bool,
                boolVal: this.filter.bool,
                bitsetObj: bfp,
                loading: false,
                count,
                bool2color
            }
        },
        watch: {
            boolVal(nu){
                if(bfp){
                    this.$emit("updateFilter", this.filter, {bool: nu});
                } else {
                    this.$emit("updateFilter", this.filter, {bool: nu}, false);
                }
            },
            filterRef(val){
                if(val){
                    if(!this.filter.bfp){
                        if(this.filter.value && !this.filter.async && this.filter.type != "date"){
                            this.evaluateFilter(
                                this.filter.value,
                                (f)=>{
                                    this.$emit("addFilter");
                                    if(val.postEval){
                                        val.postEval(f);
                                    }
                                }
                            );
                        }
                        else{
                            this.$emit("addFilter");
                        }
                    }
                }
            }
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
                        const data = {
                            params: fval
                        };
                        // ignore for now
                        if(this.idsAll){
                            data.all = "1";
                        }
                        res = (await axios.post(
                                this.cfg.urls.filter.replace("0000", this.filter.name),
                                data,
                                { headers: { "X-CSRFToken": Cookies.get("csrftoken") } }
                            )).data;
                        if(res.bfp){
                            bfp = new BitSet(res.bfp);
                        }
                    }
                    if(bfp){
                        this.count = bfp.cardinality();
                    }
                }
                else{
                    bfp = null;
                    this.count = "-";
                }
                const update = {bfp, value: fval};
                if(res && res.data){
                    update.data = res.data;
                }
                const idf = this.filter.type == "id";
                this.$emit("updateFilter", this.filter, update, !idf);
                if(post){
                    post(this.filter);
                    if(idf && this.filter.sortMap){
                        let sortOrder = false;
                        if(this.sortFilter && this.sortFilter.id == this.filter.id){
                            sortOrder = this.sortOrder;
                        }
                        this.$emit("sort", this.filter, sortOrder);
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
                    return "accent";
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
                    return "mdi-sort-variant";
                }
                else{
                    return "mdi-sort-reverse-variant";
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
        // async mounted(){

        // }
    }

</script>

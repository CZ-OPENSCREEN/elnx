<template>
    <q-card-section :horizontal="horizontal" class="items-start grid-gap-05">
        <div :class="filtersClasses" style="min-width: 320px">
            <slot name="preFilters" :selection="selection"></slot>
            
            <prefilter-select
                :cfg="cfg"
                v-model="prefiltersModel"
                :prefilters-options="prefiltersOptions"
                v-model:custom-filters="customFilterList"
                :filters="filters"
                :filters-comp="fltr"
                :filters-changed="filtersChanged"
            />
            
            <q-pagination v-if="objectsPage.length" v-model="page" input :max="pages" class="q-py-xs flex justify-center" style="border-bottom: dashed #d2d2d2 1px"></q-pagination>

            <filter-component
                :cfg="cfg"
                :sort-filter="sortBy"
                :sort-order="sortOrder"
                :localFilters="localFilters"
                :ids2fp="ids2fp"
                @filters-changed="filtersChanged"
                @sort="filterSort"
                @loaded:filters="onFiltersLoaded"
                ref="fltr"
                :ids-all="idsAll"
            ></filter-component>
            <slot name="prePagination" :selection="selection"></slot>
            <slot name="preData" :selection="selection"></slot>
        </div>
        <!-- <q-card-section :class="filtersClasses">
        </q-card-section> -->
        <div v-if="objectsPage.length" :class="dataClasses" class="q-mt-sm">
            <table-data
                :cols="cols"
                :label-col="labelCol"
                :id-col="idCol"
                :select="select"
                :selection="selection"
                :filter-map="filterMap"
                :objects="objectsPage"
                :ids="queryIds"
                :sort-by="sortBy"
                :sort-order="sortOrder"
                @sort="_colSort"
                @update:selection="selection=$event"
                v-bind="$attrs"
            >
                <template v-slot:[cs]="props" :key="cs" v-for="cs in colSlots">
                    <slot :name="cs" v-bind="props"></slot>
                </template>
            </table-data>
        </div>
        <div v-else-if="isInit" class="sx-hint flex items-center q-mt-sm q-pa-md q-pl-md fs-1 grid-gap-05 full-width">
            <i class="fas fa-info-circle q-mr-xs fs-2"></i>
            No records found
        </div>
    </q-card-section>
</template>

<script>
    import {toRefs, ref, watch} from "vue";
    import {browseComponent} from "./browse/composables/browseComponent.js";
    import FilterComponent from "./browse/Filters.vue";
    import PrefilterSelect from "./browse/PrefilterSelect.vue";
    import TableData from "./browse/TableData.vue";
    import {removablePrefilters} from "./browse/composables/prefilters.js";

    export default {
        components: {
            FilterComponent,
            PrefilterSelect,
            TableData,
        },
        props: {
            cfg: Object,
            cols: {
                type: Array,
                default(){
                    return [];
                }
            },
            labelCol: {
                type: Boolean,
                default: true
            },
            idCol: {
                type: Boolean,
                default: true
            },
            select: {
                type: Boolean,
                default: true,
            },
            prefilters: {
                type: Array,
                default(){
                    return [];
                }
            },
            init: {
                default: null,
            },
            defaultOrder: {
                type: Boolean,
                default: true,
            },
            horizontal: {
                type: Boolean,
                default: false,
            },
            localFilters: Array,
            filtersClasses: {
                default: "",
            },
            dataClasses: {
                default: "",
            },
            idsAll: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["selection"],
        setup(props){
            const {cfg, prefilters, init, defaultOrder, idsAll} = toRefs(props);

            // let prefilterId = 1;

            const {activePrefilters, prefiltersModel, prefiltersOptions} = removablePrefilters(prefilters);

            const res = browseComponent(cfg, activePrefilters, true, idsAll.value);
            const isInit = ref(false);
            const fltr = ref(null);
            const customFilterList = ref([]);

            function onFiltersLoaded(filters, cfs) {
                res.filtersLoaded(filters, cfs);
                customFilterList.value = cfs;
            }

            watch(res.objectsPage, function(){
                isInit.value = true;
            });
            res.sortOrder.value = defaultOrder.value;
            if(init.value){
                init.value(res.init);
            }
            return {
                ...res, prefiltersOptions, prefiltersModel, isInit,
                fltr, customFilterList, onFiltersLoaded
            };
        },
        methods: {
            recomputeLocalFilters(){
                this.$refs.fltr.recomputeLocalFilters();
            },
            _colSort(name){
                for(const c of this.cols){
                    if(c.name == name && c.sort){
                        if(name == this.sortBy){
                            this.sortOrder = !this.sortOrder;
                        }
                        else{
                            this.sortBy = name;
                            this.sortOrder = false;
                            this.sortMap = c.sort();
                        }
                        this.getQueryIds();
                        return;
                    }
                }
                this.colSort(name);
            }
        },
        computed: {
            colSlots(){
                const res = [];
                for(const sname of Object.keys(this.$slots)){
                    if(sname.startsWith("col-")){
                        res.push(sname);
                    }
                }
                return res;
            },
            // activePrefilters(){
            //     return this.prefilters;
            // },
        },
        watch: {
            selection(val){
                this.$emit("selection", val);
            }
        }
    }
</script>
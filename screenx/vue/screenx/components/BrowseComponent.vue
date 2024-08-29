<template>
    <q-card-section style="padding: 10px;" :horizontal="horizontal">
        <div :class="filtersClasses">
            <slot name="preFilters" :selection="selection"></slot>
            
            <q-select
                label="Prefilters" use-chips options-selected-class="text-accent"
                dense multiple :options="prefiltersOptions" v-if="prefiltersOptions.length" v-model="prefiltersModel"
                ></q-select>
            <filter-component
                :cfg="cfg"
                :sort-filter="sortBy"
                :sort-order="sortOrder"
                :localFilters="localFilters"
                :ids2fp="ids2fp"
                @filters-changed="filtersChanged"
                @sort="filterSort"
                @loaded:filters="filtersLoaded"
                ref="fltr"
            ></filter-component>
            <slot name="prePagination" :selection="selection"></slot>
            <q-pagination v-if="objectsPage.length" v-model="page" input :max="pages"></q-pagination>
            <slot name="preData" :selection="selection"></slot>
        </div>
        <!-- <q-card-section :class="filtersClasses">
        </q-card-section> -->
        <div v-if="objectsPage.length" :class="dataClasses">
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
        <q-banner v-else-if="isInit" class="flex items-center bg-sx-gray q-ma-md">
            No records found
            <template #avatar>
                <q-icon name="fa fa-info-circle"></q-icon>
            </template>
        </q-banner>
        <!-- <q-card-section v-if="objectsPage.length" :class="dataClasses">
        </q-card-section> -->
    </q-card-section>
</template>

<script>
    import {toRefs, ref, watch} from "vue";
    import {browseComponent} from "./browse/composables/browseComponent";
    import FilterComponent from "./browse/Filters";
    import TableData from "./browse/TableData";
    import {removablePrefilters} from "./browse/composables/prefilters";

    export default {
        components: {
            FilterComponent,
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
            }
        },
        emits: ["selection"],
        setup(props){
            const {cfg, prefilters, init, defaultOrder} = toRefs(props);

            // let prefilterId = 1;

            const {activePrefilters, prefiltersModel, prefiltersOptions} = removablePrefilters(prefilters);

            const res = browseComponent(cfg, activePrefilters);
            const isInit = ref(false);
            watch(res.objectsPage, function(){
                isInit.value = true;
            });
            res.sortOrder.value = defaultOrder.value;
            if(init.value){
                init.value(res.init);
            }
            return {
                ...res, prefiltersOptions, prefiltersModel, isInit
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
<template>
    <div>
        <q-select
            v-model="filterVal"
            use-input
            options-dense
            label="Select filter"
            :options="filterOptions"
            @filter="filterFn"
            option-value="name"
            :option-label="x=>x.viewLabel||x.label"
            dense
            outlined
            rounded
            bg-color="white"
            class="q-pa-sm"
            ref="select"
            @new-value="enter"
        >
            <template #prepend>
                <q-icon name="fa fa-search"></q-icon>
            </template>
            <template #append v-if="$slots.appendFilters">
                <slot name="appendFilters" :add-filter="addFilter" :filters="filterList"></slot>
            </template>
            <template #after v-if="$slots.afterFilters">
                <slot name="afterFilters" :add-filter="addFilter" :filters="filterList"></slot>
            </template>
            <template #option="scope">
                <q-item v-bind="scope.itemProps" :clickable="scope.opt.clickable === false ? false : true">
                    <component @add-filter="addFromComponent" :is="scope.opt.component" v-if="scope.opt.component" :opt="scope.opt" />
                    <q-item-section v-else>
                        {{scope.label}}
                    </q-item-section>
                </q-item>
                
            </template>
        </q-select>

        <!--slot name="preFilters"></slot-->

        <div>
            <draggable
                v-model="filters"
                item-key="id"
                class="q-px-xs d-grid grid-gap-025"
                @update="$emit('filtersChanged', filters)"
                ghost-class="bg-grey-3"
                handle=".sort-handle"
            >
                <!-- :filter-url="cfg.urls.filter" -->
                <template #item={element}>
                    <filter-wrapper
                        :cfg="cfg"
                        :filter="element"
                        @remove-filter='removeFilter'
                        @update-filter='updateFilter'
                        @add-filter='$emit("filtersChanged", filters)'
                        @sort="sort"
                        :sortFilter="sortFilter"
                        :sortOrder="sortOrder"
                        :ids2fp="ids2fp"
                        :ref="wrapRefs"
                        :filter-types="filterTypes"
                        :ids-all="idsAll"
                    ></filter-wrapper>
                </template>
            </draggable>
        </div>
    </div>
</template>

<script>
    import axios from 'axios';
    import Draggable from "vuedraggable";
    import {ref, toRefs, nextTick} from "vue";

    import {getSortmap} from "./composables/browseComponent.js";
    import FilterWrapper from "./FilterWrapper.vue";
    import {hasKey, keySort} from "@screenx/core/utils.js";
    import {getClass as getBrowse} from "../../config/browse.js";

    let filterCounter = 0;

    export default {
        components: {
            FilterWrapper,
            Draggable
        },
        props: {
            cfg: Object,
            sortFilter: {},
            sortOrder: Boolean,
            localFilters: {
                type: Array,
                default(){
                    return [];
                },
            },
            ids2fp: Function,
            filterSelect: Function,
            idsAll: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["filtersChanged", "sort", "loaded:filters"],
        setup(props){
            const {cfg} = toRefs(props);
            const filterList = ref([]);

            const customFilterList = ref([]);
            const browse = getBrowse(cfg.value);
            const filterTypes = browse.filters;

            const filterOptions = ref([]);
            const filterVal = ref("");
            const filters =  ref([]);
            const fwraps = ref([]);
            const select = ref(null)

            function getFulltext(val){
                return {
                    name: "filter",
                    label: "Fulltext filter",
                    type: "str",
                    sortable: false,
                    value: {
                        value: val,
                    },
                    filterProps: {
                        noMode: true,
                    }
                }
            }

            function addFilter(opt){
                if(opt.type == 'filter'){
                    opt = getFulltext(opt.value.value);
                }
                const filter = {
                    bfp: null,
                    bool: "and",
                    id: `filter-${filterCounter++}`,
                };
                for(const key of Object.keys(opt)){
                    filter[key] = opt[key];
                }
                filters.value.push(filter);
                return filter;
            }

            function addFromComponent(name, value){
                for(const f of filterList.value){
                    if(f.name == name){
                        addFilter({...f, value: value});
                        break;
                    }
                }
                // console.log(name, value, filterList.value);
            }

            return {
                select, filterList, 
                filterTypes, filterOptions, filterVal, filters, fwraps, customFilterList,
                addFromComponent, addFilter, getFulltext,
            }
        },
        methods: {

            async enter(val){
                this.filterVal = this.getFulltext(val);
                // this.addFulltext(val);
                this.select.updateInputValue("", false);
                await this.$nextTick();
                this.select.hidePopup();
            },
            async getFilters(){
                // const res = [];
                const custom = [];
                const allFilters = (await axios.get(this.cfg.urls.getFilters)).data;
                const res = allFilters.filters;

                for(const f of allFilters.custom_filters){
                    f.filters = f.filters;
                    custom.push(f);
                }

                res.push(...this.localFilters);
                res.sort(keySort(f=>f.label));
                return [res, custom];
            },

            filterDefault(val){
                const res = [];
                val = val.toLowerCase();
                for(const f of this.filterList){
                    if(f.hide){
                        continue;
                    }
                    if(val === '' || f.label.toLowerCase().indexOf(val) > -1){
                        res.push(f);
                    }
                }
                return res;
            },
            async filterFn(val, update){
                if(this.filterSelect){
                    this.filterOptions = await this.filterSelect(val, this.filterList, this.filterDefault);
                }
                else{
                    this.filterOptions = this.filterDefault(val);
                }
                update();
            },
            removeFilter(id){
                let filter;
                for(let i = 0; i < this.filters.length; i++){
                    if(this.filters[i].id == id){
                        filter = this.filters.splice(i, 1)[0];
                    }
                }

                if(this.sortFilter === filter){
                    this.$emit("sort", null, false, false);
                }

                this.$emit("filtersChanged", this.filters);

            },
            updateFilter(filter, update, refresh=true){
                for(const key of Object.keys(update)){
                    filter[key] = update[key];
                }
                if(refresh){
                    this.$emit("filtersChanged", this.filters);
                }
            },
            sortByIndex(filterIndex, order=null, refresh=true){
                return this.sort(this.filters[filterIndex], order, refresh);
            },
            async sort(filter, order=null, refresh=true){
                if(filter.sort){
                    filter.sortMap = filter.sort();
                }
                if(!filter.sortMap){
                    let subtype = null;
                    if(filter.subtypeAttr && hasKey(filter.value, filter.subtypeAttr)){
                        subtype = filter.value[filter.subtypeAttr];
                    }
                    filter.sortMap = await getSortmap(this.cfg, filter.name, subtype);
                }

                if(filter === this.sortFilter){
                    this.$emit(
                        "sort",
                        this.sortFilter,
                        order !== null ? order : !this.sortOrder,
                        refresh,
                    );
                }
                else{
                    this.$emit("sort", filter, order !== null ? order : false, refresh);
                }

            },
            recomputeLocalFilters(){
                let update = false;
                for(let idx=0; idx<this.filters.length; idx++){
                    const f = this.filters[idx];
                    if(f.filter){
                        this.fwraps[idx].evaluateFilter(f.value);
                        // f.bfp = this.ids2fp(f.filter(f.value));
                        // update = true;
                    }
                }
                if(update){
                    this.$nextTick(()=>{
                        this.$emit("filtersChanged", this.filters);
                    })
                }
            },
            wrapRefs(el){
                if(el){
                    this.fwraps.push(el);
                }
            }
        },
        watch: {
            filterVal(nu){
                if(nu){
                    this.addFilter(nu);
                    this.filterVal = "";
                }
            },
        },
        beforeUpdate() {
            this.fwraps = [];
        },
        async mounted(){
            [this.filterList, this.customFilterList] = await this.getFilters();
            this.$emit("loaded:filters", [...this.filterList], [...this.customFilterList]);
        },
    }
</script>
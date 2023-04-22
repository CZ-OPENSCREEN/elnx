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
            class="q-ma-sm"
            ref="select"
            @new-value="enter"
        >
            <template #prepend>
                <q-icon name="fa fa-search"></q-icon>
            </template>
            <template #after v-if="structureFilter">
                <q-btn icon="far fa-hexagon" color="primary" @click="sketcherDialog=true">
                    <q-tooltip>Structure search</q-tooltip>
                </q-btn>
            </template>
        </q-select>
        
        <slot name="preFilters"></slot>

        <div>
            <!-- <div v-if="filters.length">Filters:</div> -->
            <draggable
                v-model="filters"
                item-key="id"
                class="q-px-sm"
                @update="$emit('filtersChanged', filters)"
                ghost-class="bg-grey-3"
                handle=".sort-handle"
            >
                <template #item={element}>
                    <filter-wrapper
                        :filter="element"
                        @remove-filter='removeFilter'
                        @update-filter='updateFilter'
                        @add-filter='$emit("filtersChanged", filters)'
                        @sort="sort"
                        :filter-url="cfg.urls.filter"
                        :sortFilter="sortFilter"
                        :sortOrder="sortOrder"
                        :ids2fp="ids2fp"
                        :ref="wrapRefs"
                    ></filter-wrapper>
                </template>
            </draggable>
        </div>
        <q-dialog v-model="sketcherDialog">
            <component :is="sketcher" class="bg-white" @structure-search="addFilter({...structureFilter, value: $event}); sketcherDialog=false;" />
        </q-dialog>
    </div>
</template>

<script>
    import axios from 'axios';
    import Draggable from "vuedraggable";
    import {ref, watch} from "vue";

    import structureCfg from "/config/structure";

    import {getSortmap} from "./composables/browseComponent";
    import FilterWrapper from "./FilterWrapper";
    import {hasKey} from "/src/screenx/utils";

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
        },
        emits: ["filtersChanged", "sort", "loaded:filters"],
        setup(){
            const filterList = ref([]);
            const structureFilter = ref(null);
            // watch(filterList, function(val){
            //     for(const f of val){
            //         if(f.type == "structure"){
            //             structureFilter.value = f;
            //             break;
            //         }
            //     }
            // });

            const sketcherDialog = ref(false);

            return {
                select: ref(null), filterList, structureFilter, sketcherDialog, sketcher: structureCfg.sketcher,
            }
        },
        data(){
            return {
               filterOptions: [],
               filterVal: "",
               filters: [],
               fwraps: [],
            }
        },
        methods: {
            async enter(val){

                this.filterVal = {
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
                this.select.updateInputValue("", false);
                await this.$nextTick();
                this.select.hidePopup();
            },
            async getFilters(){
                const res = []
                for(const f of (await axios.get(this.cfg.urls.getFilters)).data.filters){
                    if(f.type == "structure"){
                        this.structureFilter = f;
                    }
                    else{
                        res.push(f);
                    }
                }
                res.push(...this.localFilters);
                res.sort((a, b)=>{
                    const al = a.label, bl = b.label;
                    if(al < bl){
                        return -1;
                    }
                    else if(al == bl){
                        return 0;
                    }
                    else{
                        return 1;
                    }
                });
                return res;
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
                let res;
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
            addFilter(opt){
                const filter = {
                    bfp: null,
                    bool: "and",
                    id: `filter-${filterCounter++}`,
                };
                for(const key of Object.keys(opt)){
                    filter[key] = opt[key];
                }
                this.filters.push(filter);
                return filter;
                // this.$emit("filtersChanged", this.filters);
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
            this.filterList = await this.getFilters();
            this.$emit("loaded:filters", [...this.filterList, ...(this.structureFilter ? [this.structureFilter] : [])]);
        },
    }
</script>
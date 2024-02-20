<template>
    <div>

        <q-btn class="q-pa-sm" label="Custom filters" flat>
            <q-menu style="display: block">
                <q-list>
                    <q-item v-for="(o, index) in customFilterList" :key="index">
                        <q-item-section @click="test(o)" top>{{ o.name }}</q-item-section>
                        <q-item-section top side>
                            <q-btn flat icon="fa fa-trash" @click="deleteCustomFilter(o)" />
                        </q-item-section>
                    </q-item>
                </q-list>
            </q-menu>
        </q-btn>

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
            <template #after v-if="sketcher && structureFilter">
                <q-btn icon="far fa-hexagon" color="primary" @click="sketcherDialog=true">
                    <q-tooltip>Structure search</q-tooltip>
                </q-btn>
            </template>
        </q-select>

        <div class="q-pa-sm" v-if="true">
            Current filters <q-btn icon="far fa-save" flat @click="saveCustomFilterPrompt = true" />

            <q-dialog v-model="saveCustomFilterPrompt" persistent>
              <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Custom filter</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
                  <q-input dense v-model="customFilterName" autofocus @keyup.enter="saveCustomFilter(); saveCustomFilterPrompt = false;" />
                </q-card-section>

                <q-card-actions align="right" class="text-primary">
                  <q-btn flat label="Cancel" v-close-popup />
                  <q-btn flat label="Add/update filter" @click="saveCustomFilter()" v-close-popup />
                </q-card-actions>
              </q-card>
            </q-dialog>
        </div>
        <!--slot name="preFilters"></slot-->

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
                <!-- :filter-url="cfg.urls.filter" -->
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
                        :filter-types="filterTypes"
                    ></filter-wrapper>
                </template>
            </draggable>
        </div>
        <q-dialog v-model="sketcherDialog" v-if="sketcher">
            <component :is="sketcher" class="bg-white" @structure-search="addFilter({...structureFilter, value: $event}); sketcherDialog=false;" />
        </q-dialog>
    </div>
</template>

<script>
    import axios from 'axios';
    import {Cookies} from 'quasar';
    import Draggable from "vuedraggable";
    import {ref, reactive, toRefs} from "vue";
    import {getSettings} from "@screenx/core/utils";

    const structureCfg = getSettings().structure;

    import {getSortmap} from "./composables/browseComponent";
    import FilterWrapper from "./FilterWrapper";
    import {hasKey} from "@screenx/core/utils";
    import {getClass as getBrowse} from "../../config/browse";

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
        setup(props){
            const {cfg} = toRefs(props);
            const filterList = ref([]);
            const structureFilter = ref(null);
            const sketcherDialog = ref(false);

            const customFilterList = ref([]);
            const browse = getBrowse(cfg.value);
            const filterTypes = browse.filters;

            const filterOptions = ref([]);
            const filterVal = ref("");
            const filters =  ref([]);
            const fwraps = ref([]);

            const saveCustomFilterPrompt = ref(false);
            const customFilterName = ref("");

            function saveCustomFilter() {
                const fs = [];
                for (const f of filters.value) {
                    let {bfp, ...filter} = f;
                    fs.push(filter);
                }
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("name", customFilterName.value);
                fd.set("filters", JSON.stringify(fs));
                axios.post('saveCustomFilter', fd);
            };

            function deleteCustomFilter(filter) {
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("name", filter.name);
                axios.post('deleteCustomFilter', fd);
            }

            return {
                select: ref(null), filterList, structureFilter, sketcherDialog, sketcher: structureCfg?.sketcher,
                filterTypes, filterOptions, filterVal, filters, fwraps,
                customFilterList, saveCustomFilter, saveCustomFilterPrompt, customFilterName, deleteCustomFilter,
                testx: ref(null)
            }
        },
        methods: {
            test(customFilter) {
                for (const filter of customFilter.filters) {
                    this.addFilter(filter);
                }
            },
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
                const res = [];
                const custom = [];
                const allFilters = (await axios.get(this.cfg.urls.getFilters)).data;
                for(const f of allFilters.filters){
                    if(f.type == "structure"){
                        this.structureFilter = f;
                    }
                    else{
                        res.push(f);
                    }
                }

                for(const f of allFilters.custom_filters){
                    f.filters = JSON.parse(f.filters);
                    custom.push(f);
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
            this.$emit("loaded:filters", [...this.filterList, ...(this.structureFilter ? [this.structureFilter] : [])]);
        },
    }
</script>
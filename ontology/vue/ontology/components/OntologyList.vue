<template>
    <q-table
        row-key="value"
        :rows="rows" :columns="columns" v-model:pagination="pagination"
        :loading="loading" @request="onRequest" ref="table" :filter="filter"
        :selection="selection" @update:selected="updateSelected" :selected="selected"

     >
        <template #top-right>
            <div class="q-gutter-md flex items-center">
                <q-toggle label="Selected" :model-value="showSelected" @update:model-value="showSelected=$event;rsid();"></q-toggle>
                <q-input debounce="300" v-model="filter" placeholder="Search" clearable>
                     <template #append>
                        <q-icon name="fa fa-search"></q-icon>
                     </template>
                 </q-input>
                 <slot name="top-right"></slot>
            </div>
        </template>

        <template #header-selection>
             <div></div>
        </template>

        <template v-slot:body-selection="scope">
            <q-checkbox :disable="selectionDisabled" v-model="scope.selected" />
        </template>

         <template #body-cell-id="props">
            <q-td :props="props">
                <a :href="serviceOntologyHref({service: props.row.service, value: props.row.value})">{{props.value}}</a>
            </q-td>
         </template>
     </q-table>
</template>

<style scoped>
    .text-wrap{
        white-space: normal;
    }
</style>

<script>
    import axios from "axios";
    import {ref, reactive, onMounted, toRefs, computed} from "vue";
    import {debounce, Cookies, Notify} from "quasar";

    import {urls} from "@screenx/core/utils";
    
    import {serviceOntologyHref, ontologyLabels} from "./composables";

    export default {
        props: {
            selectedIds: Array,
            selectionDisabled: {
                type: Boolean,
                default: false,
            }
        },
        emits: ["update:selectedIds"],
        setup(props, {attrs, emit}){
            const {group, selectedIds} = toRefs(props);
            const rows = ref([]);
            const columns = ref([
                {
                    name
                },
                {
                    name: "id", field: "value", label: "ID", sortable: true, align: "left"
                },
                {
                    name: "name", field: "label", label: "Ontology name", sortable: true, align: "left"
                },
                {
                    name: "description", field: "description", label: "Description", classes: "text-wrap", align: "left"
                }
            ]);
            const loading = ref(false);
            const filter = ref("");
            const table = ref(null);
            const selected = ref([]);
            const showSelected = ref(false);
            const pagination = ref({
                sortBy: 'name',
                descending: false,
                page: 1,
                rowsPerPage: 20,
                rowsNumber: 0
            });

            const rsid = debounce(function(){
                table.value.requestServerInteraction();
            });
            const ids = computed(function(){
                return selected.value.map(s=>s.value);
            })


            let init = false;

            function cache(res){
                for(const {value, service, label} of res){
                    if(!ontologyLabels.has(value)){
                        ontologyLabels.set(value, {
                            service, title: label,
                        });
                    }
                }
            }

            async function initData(){
                if(selectedIds.value.length){
                    const res = (await axios.get(
                        await urls("ontology:ols-ontology-search"),
                        {   
                            params:{
                                ids: JSON.stringify(selectedIds.value),
                            }
                        }
                    )).data.results;
                    cache(res);
                    selected.value = res;
                }
            }

            async function onRequest(props){
                loading.value = true;
                const {sortBy, descending: desc, page, rowsPerPage: onPage} = props.pagination;
                const params = {
                    sortBy, desc, page, onPage,
                    q: filter.value,
                };
                if(showSelected.value){
                    params.ids = JSON.stringify(ids.value);
                }
                const {count, results} = (await axios.get(
                    await urls("ontology:ols-ontology-search"),
                    {
                        params
                    }
                )).data
                cache(results);
                pagination.value.rowsNumber = count;
                pagination.value.sortBy = sortBy;
                pagination.value.descending = desc;
                pagination.value.page = page;
                pagination.value.rowsPerPage = onPage;
                rows.value = results;
                loading.value = false;
                if(!init){
                    initData();
                }
                init = true;
            }

            const selection = ref("none");

            if(selectedIds.value){
                selection.value = "multiple";

            }

            function updateSelected(val){
                selected.value = val;
                emit("update:selectedIds", ids.value);
            }

            onMounted(async function(){
                table.value.requestServerInteraction();
            });


            return {
                rows, columns, pagination, loading, filter, onRequest, table, selected, showSelected, rsid, serviceOntologyHref, selection,
                updateSelected
            }
        }
    }
</script>
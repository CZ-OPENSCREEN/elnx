<template>
    <q-table
        flat title="Select ontologies" row-key="value"
        :rows="rows" :columns="columns" v-model:pagination="pagination"
        :loading="loading" @request="onRequest" ref="table" :filter="filter"
        selection="multiple" v-model:selected="selected"

     >
         <template #top-right>
            <div class="q-gutter-md flex items-center">
                <q-toggle label="Selected" :model-value="showSelected" @update:model-value="showSelected=$event;rsid();"></q-toggle>
                <q-input debounce="300" v-model="filter" placeholder="Search" clearable>
                     <template #append>
                         <q-icon name="fa fa-search"></q-icon>
                     </template>
                 </q-input>
                 <q-btn label="Save" color="accent" icon="fa fa-check-circle" @click="submit"></q-btn>
            </div>
         </template>

         <template #header-selection>
             <div></div>
         </template>

         <template #body-cell-id="props">
            <q-td :props="props">
                <a :href="serviceOntologyHref({service: props.row.service, name: props.row.value})">{{props.value}}</a>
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
    import {serviceOntologyHref} from "@screenx/ontology/components/composables";

    export default {
        props: ["group"],
        setup(props){
            const {group} = toRefs(props);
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

            async function initData(){
                const res = (await axios.get(await urls("projects:onto-group-ontologies", [group.value.pk]))).data.results;
                
                if(res.length){
                    selected.value = (await axios.get(
                        await urls("ontology:ols-ontology-search"),
                        {   
                            params:{
                                ids: JSON.stringify(res),
                            }
                        }
                    )).data.results;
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

            onMounted(async function(){
                table.value.requestServerInteraction();
            });


            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("ontologies", JSON.stringify(ids.value));
                const resp = (await axios.post(await urls("projects:onto-group-ontologies", [group.value.pk]), fd)).data;
                let type, message;
                if(resp.status){
                    type = "positive";
                    message = "Ontology settings updated";
                }
                else{
                    type = "negative";
                    message = resp.error;
                }
                Notify.create({type, message});
            }


            return {
                rows, columns, pagination, loading, filter, onRequest, table, selected, showSelected, rsid, serviceOntologyHref,
                submit
            }
        }
    }
</script>
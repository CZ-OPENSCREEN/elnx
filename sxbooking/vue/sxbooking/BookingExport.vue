<template>
    <div>
        <div>
            <form ref="formRef" class="flex q-gutter-sm items-center">
                <component class="export-filter" :is="fieldType(f)" v-bind="fields[f]" v-for="f in form.field_list" />
                <q-toggle toggle-indeterminate label="Rejected" v-model="rejected"></q-toggle>
                <input type="hidden" name="rejected" :value="rejectedValue">
                <!-- <q-input v-bind="fields.year" step="1" />
                <q-select v-bind="fields.resources"></q-select> -->
                <!-- <q-select
                    use-input use-chips :multiple="true"
                    @filter="filterRes" v-model="filters.resources"
                    name="resource" label="Resources" option-value="id"
                    :options="resourceOpts"
                />
                <model-autocomplete
                    multiple use-chips label="User" v-model="filters.user"
                    model="screenx.User" name="user"
                /> -->
            </form>
        </div>
        <q-table :pagination="pagination" :rows="data" :columns="columns" row-key="id">
            <template #body-cell-rejected="props">
                <q-td :props="props">
                    <q-icon :name="`fa fa-${props.value ? 'check' : 'times'}`"></q-icon>
                    <q-tooltip v-if="props.value">By: {{props.row.rejected_by}}: {{props.row.rejected_reason || 'no reason given'}}</q-tooltip>
                </q-td>
            </template>
        </q-table>
    </div>
</template>

<style scoped>
    .export-filter{
        min-width: 150px;
    }
</style>

<script>
    import axios from "axios";
    import {ref, toRefs, computed, watch} from "vue";
    import {Cookies, debounce, date} from "quasar";
    import {urls, downloadFile} from "@screenx/core/utils";
    import {form as djform} from "@maddogcz/djangoforms";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete";
    import Papa from 'papaparse';

    export default {
        props: {
            urlName: String,
            resources: Array,
            form: Object,
            exportExclude: {
                type: Array,
                default(){
                    return [];
                }
            },
            exportExtraColumns: {
                type: Array,
                default(){
                    return [];
                }
            },
            resourceName: String,
        },
        components: {ModelAutocomplete},
        setup(props){
            const {urlName, resources, form, exportExclude, exportExtraColumns, resourceName} = toRefs(props);

            const {fieldsCfg, fieldType, data: formData} = djform(form);
            const resMap = computed(function(){
                const res = {};
                for(const r of resources.value){
                    res[r.id] = r;
                    if(r.children){
                        for(const ch of r.children){
                            res[ch.id] = ch;
                        }
                    }
                }
                return res;
            });

            const data = ref([]);
            const formRef = ref(null);

            async function getBookings(){
                const fd = new FormData(formRef.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                // fd.set("year", 2024);
                const resp = await axios.post(await urls(`${urlName.value}-export`), fd);
                const bookings = [];
                const bids = new Set();
                for(const bday of Object.values(resp.data)){
                    for(const bsrc of Object.values(bday)){
                        for(const bkg of bsrc){
                            if(!bids.has(bkg.id)){
                                bids.add(bkg.id);
                                bookings.push(bkg);
                            }
                        }
                    }
                }
                data.value = bookings;
                console.log(data.value[0]);
            }

            function fmtTime(d){
                const [h, m, s] = d.toLocaleTimeString().split(":");
                return `${h}:${m}`;
            }

            function fmtDateSmart(d, {end, whole_day}){
                const date = new Date(d);
                end = new Date(end);
                const dds = date.toLocaleDateString();
                const eds = end.toLocaleDateString();
                const sameDay = dds == eds;
                if(whole_day){
                    if(sameDay){
                        return dds;
                    }
                    return `${dds} - ${eds}`
                }
                else if(sameDay){
                    return `${dds} ${fmtTime(date)} - ${fmtTime(end)}`
                }
                return `${date.toLocaleString()} - ${end.toLocaleString()}`;
            }

            function resFormat(r){
                return resMap.value[r]?.label || `resource ${r}`;
            }

            const typeMap = computed(function(){
                const res = {};
                for(const [val, label] of form.value.fields._type.choices){
                    res[val] = label;
                }
                return res;
            });

            const resFld = form.value.fields[resourceName.value];
            const resLabel = resFld?.label || "Resource";
            
            const _columns = [
                {name: "user", label: "User", field: "userLabel"},
                {name: "resource", label: resLabel, field: "resource", format: resFormat},
                {name: "from", label: "Date", field: "date", format: fmtDateSmart},
                // {name: "to", label: "To", field: "end", format: fmtDate},
                {name: "type", label: "Type", field: "type", format(val){return typeMap.value[val]}},
                {name: "label", label: "Label", field: "label"},
                {name: "rejected", label: "Rejected", field: "rejected"},
            ]

            const columns = computed(function(){
                const res = [];
                const exclude = new Set(exportExclude.value);
                for(const c of _columns){
                    if(!exclude.has(c.name)){
                        res.push(c);
                    }
                }
                res.push(...exportExtraColumns.value);
                return res;
            });

            const columnsExport = computed(function(){
                const res = [];
                for(const c of columns.value){
                    if(c.name == "from"){
                        res.push(
                            {name: "from", label: "From", field: "date",},
                            {name: "to", label: "To", field: "end",},
                            {name: "duration", label: "Duration", field: "duration",},
                        )
                    }
                    else if(c.name == "rejected"){
                        if(rejected.value !== false){
                            res.push(
                                {name: "rejected", label: "Rejected", field: "rejected", format(r){return r ? "TRUE" : "FALSE"}},
                                {name: "rejected_reason", label: "Rejected reason", field: "rejected_reason", format(v, r){
                                    return r.rejected ? `${r.rejected_by}: ${v || "no reason given"}` : "";
                                }},
                            )
                        }
                    }
                    else{
                        res.push(c)
                    }
                }
                return res;
            });

            const pagination = ref({rowsPerPage: 20});

            const filterChange = debounce(getBookings, 1000);
            const rejected = ref(false);
            const rejectedValue = computed(function(){
                return rejected.value === true ? 1 : rejected.value === false ? 0 : null;
            });

            watch([formData, rejected], function(old, nu){
                filterChange();
            }, {deep: true});

            const resourceOpts = ref([]);

            function filterRes(val, update){
                update(function(){
                    const res = [];
                    for(const o of Object.values(resMap.value)){
                        if(!val || o.label.toLowerCase().includes(val.toLowerCase())){
                            res.push(o)
                        }
                    }
                    resourceOpts.value = res;
                });
            }

            function toCsv(){
                const d = new Date();
                const edata = [];
                for(const row of data.value){
                    const erow = {};
                    for(const {label, field, format} of columnsExport.value){
                        let val = row[field];
                        if(format){
                            val = format(val, row);
                        }
                        erow[label] = val;
                    }
                    edata.push(erow);
                }
                downloadFile(
                    new Blob([Papa.unparse(edata)], {type: "text/csv"}),
                    `${urlName.value}-booking-export_${date.formatDate(d, "YYYY-MM-DD_HH-MM-SS")}.csv`
                );
            }

            return  {
                data, columns, pagination, /*filters, */formRef, resourceOpts, filterRes,
                fields: fieldsCfg(), fieldType, toCsv, rejected, rejectedValue
            }
        }
    }
</script>
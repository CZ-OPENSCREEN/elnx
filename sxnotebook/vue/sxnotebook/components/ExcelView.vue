<template>
    <template v-if="sheets">
        <q-tabs v-model="sheet" v-if="!(sheets.length == 1 && sheets[0] == 'csv')">
            <q-tab :name="s" :label="s" v-for="s in sheets" :key="s" ></q-tab>
        </q-tabs>
        <div>
            <div v-html="data[sheet] || ''"></div>
            <q-inner-loading :showing="data[sheet] === undefined"></q-inner-loading>        
        </div>
    </template>
    <q-inner-loading :showing="sheets.length == 0"></q-inner-loading>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs, watch} from "vue";
    import {urls} from "@screenx/core/utils.js";

    export default {
        props: ["fileId"],
        setup(props){
            const {fileId} = toRefs(props);
            const sheets = ref([]);
            const sheet = ref(null);
            const data = ref({});

            async function getData(sht=null){
                const args = [fileId.value];
                if(sht){
                    args.push(sht);
                }
                const res = (
                    await axios.get(
                        await urls(`notebook:preview-xls${sht ? '-sheet' : ''}`, args)
                    )
                ).data;
                if(res.sheets){
                    sheets.value.push(...res.sheets);
                    sheet.value = res.sheets[0];
                    sht = sheet.value
                }
                data.value[sht] = res.sheet;
            }
            getData();

            watch(sheet, function(val){
                if(!data.value[val]){
                    getData(val);
                }
            });

            return {
                sheets, data, sheet
            }
        }

    }
</script>
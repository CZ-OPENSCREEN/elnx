<template>
    <div>
        {{filter.label}}
        <q-btn icon="fas fa-sync" @click="bindW();getChoices()" v-if="!choices.length"></q-btn>
        <template v-for="(choice, index) in choices" :key="index">
            <div v-if="numbers[index].size">{{choice.label}} {{numbers[index].size}}</div>
        </template>
    </div>
</template>

<script>
import "flot";
import {ref, toRefs, onMounted, computed} from "vue";
import axios from "axios";
import qs from "qs";
import {Cookies} from "quasar";
import BitSet from "bitset";
export default {
    name: "StatPlot",
    props: ["filter", "activeSet", "cfg", "allSet", "ids"],

    setup(props) {
        const {filter, activeSet, cfg, allSet, ids} = toRefs(props);
        const choices = ref([]);

        async function getBitset(filtername, value) {
            const params = qs.stringify({
                            "params": JSON.stringify({value: value}),
                            "csrfmiddlewaretoken": Cookies.get("csrftoken"),
                        });
            const res = await axios.post(`${cfg.value.urls.filter.replace("0000", filtername)}`, params);
            const bfp = new BitSet(res.data.bfp);
            return {"bfp": bfp};
        }

        function getQueryIds(bfp){
            const q = new Set();
            let queryFp = bfp.clone();

            let idx = 0;
            for(const b of queryFp){
                if(b){
                    q.add(ids.value[idx]);
                }
                idx++;
            }
            return q;
        }

        async function getFilter() {
            const chs = [];
            if (filter.value.type === "select") {
                const res = await axios.get(filter.value.modelAutocomplete, {
                    params: {
                        model: filter.value.model,
                        q: "__GET__",
                        get_all: true
                    }
                });
                if(res.data){
                    for(const obj of res.data.results){
                        chs.push({
                            label: obj._label,
                            value: obj.pk,
                        });
                    }
                }
            }

            const promises = [];
            for (const choice of chs) {
                promises.push(
                    getBitset(filter.value.name, [choice.value]).then((res) => {
                        choice.ids = getQueryIds(res.bfp)})
                );
            }
            await Promise.all(promises);
            return chs;
        }


        async function getChoices() {
            getFilter().then((res) => {
                choices.value = res;
            });
        }

        function intersection(mySet1, mySet2) {
          const intersection = new Set();
          for (const x of mySet1) {
              if (mySet2.has(x)) {
                  intersection.add(x);
              }
          }
          return intersection;
        }

        const numbers = computed(()=>{
            const chs = [];
            //allSet.value.size;
            for (const choice of choices.value) {

                if (choice.ids) {
                    chs.push(intersection(choice.ids, activeSet.value));
                } else {
                    chs.push(new Set());
                }
            }
            return chs;
        });

        return {choices, getChoices, numbers};
    },
    methods: {
        bindW() {
            window.sp = this;
        }
    }
}
</script>

<style scoped>

</style>
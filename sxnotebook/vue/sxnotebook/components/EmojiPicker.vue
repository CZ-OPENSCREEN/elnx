<template>
    <div style="width: 400px;" id="emoji-picker">
        <q-tabs v-model="category" @update:model-value="scroll(category)">
            <q-tab v-for="c in categories" :icon="`far fa-${c.icon}`" :name="c.label">
                <q-tooltip>{{c.label}}</q-tooltip>
            </q-tab>
        </q-tabs>
        <q-virtual-scroll
            style="height: 300px; width: 400px;"
            :items="items" v-slot="{item, index}" ref="virtualScroll"
        >
            <q-item
                class="category" v-if="item.category" :key="item.label" style="height: 50px;"
                v-intersection="onIntersect" :data-category="item.label" :data-index="index"
            >
                <q-item-section>{{item.label}}</q-item-section>
            </q-item>

            <q-item class="emoji-row q-py-none" :key="`row-${index}`" v-else
                :data-category="item.label" :data-index="index" v-intersection="onIntersect">
                <div class="emoji" v-for="i in item" :key="i.emoji" @click="insert(i.emoji)">
                    {{i.emoji}}
                </div>
            </q-item>

            
        </q-virtual-scroll>
    </div>
</template>

<style scoped>
    .emoji-row{
        display: grid;
        grid-template-columns: repeat(8, 12.5%);

    }

    .emoji{
        cursor: pointer;
        font-size: 35px;
    }
</style>

<style>
    #emoji-picker .q-tab{
        padding: 0px;
    }
</style>

<script>
    import {ref, computed} from "vue";

    import emojis from "../composables/emojis.json";

    export default {
        // props: ["emoji"],
        emits: ["insert"],
        setup(props){
            const categoriesSet = new Set();
            const items = ref([]);
            let last = null;
            let row = [];
            const category2idx = ref({});
            let i = 0;
            for(const e of emojis){
                const cat = e.category;
                if(!last || last.category != cat){
                    if(row.length){
                        items.value.push(row);
                        i++;
                    }
                    items.value.push({
                        category: true,
                        label: cat,
                    });
                    category2idx.value[cat] = i;
                    i++;
                    row = [];
                    // row.category = cat;
                }
                if(!categoriesSet.has()){
                    categoriesSet.add(e.category);
                }
                row.push(e);
                if(row.length == 8){
                    items.value.push(row)
                    i++;
                    row = [];
                    // row.category = cat;
                }
                last = e;
            }
            if(row.length){
                items.value.push(row);
                i++;
            }

            const cat2icon = {
                people: "smile",
                nature: "squirrel",
                foods: "hamburger",
                activity: "futbol",
                places: "car",
                objects: "lightbulb",
                symbols: "hashtag",
                flags: "flag",
            }

            const categories = computed(function(){
                const res = [];
                for(const c of categoriesSet){
                    res.push({
                        label: c,
                        icon: cat2icon[c.toLowerCase()],
                    });
                }
                return res;
            });
            const category = ref(categories.value[0].label);

            const virtualScroll = ref(null);
            function scroll(c){
                // console.log();
                virtualScroll.value.scrollTo(category2idx.value[c], 'start');
            }

            const inView = {};


            function updateVal(){
                const ivs = new Set(Object.values(inView));
                for(const c of categories.value){
                    if(ivs.has(c.label)){
                        category.value = c.label;
                        break;
                    }
                }
            }

            function onIntersect(entry){

                if(entry.isIntersecting === true){
                    inView[entry.target.dataset.index] = entry.target.dataset.category
                    updateVal();
                }
                else {
                    delete inView[entry.target.dataset.index];
                    // inView.delete(entry.target.dataset.category);
                    updateVal();
                }
            }

            return {
                items, categories, category, virtualScroll, scroll, onIntersect
            }


        }
    }
</script>
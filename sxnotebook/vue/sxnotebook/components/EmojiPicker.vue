<template>
    <div style="width: 400px;" id="emoji-picker">
        <q-tabs v-model="category" @update:model-value="scroll(category)">
            <q-tab v-for="c in categories" :icon="c.icon" :name="c.label" :disable="category2idx[c.label] === undefined">
                <q-tooltip>{{c.label}}</q-tooltip>
            </q-tab>
        </q-tabs>
        <q-input dense label="Search emoji" filled class="q-mt-sm" v-model="searchValue" @update:model-value="search" clearable></q-input>
        <q-virtual-scroll
            style="height: 400px; width: 400px;" :virtual-scroll-item-size="52"
            :items="items" v-slot="{item, index}" ref="virtualScroll"
        >
            <q-item
                class="category" v-if="item.category" :key="item.key" style="height: 50px;"
                v-intersection="onIntersect" :data-category="item.label" :data-index="index"
            >
                <q-item-section>{{item.label}}</q-item-section>
            </q-item>

            <q-item class="emoji-row q-py-none" :key="item.key" v-else
                :data-category="item.label" :data-index="index" v-intersection="onIntersect">
                <div class="emoji" v-for="i in item.emojis" :key="i.emoji" @click="$emit('insert', i.emoji)">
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
    import {ref, computed, nextTick} from "vue";
    import {debounce} from "quasar";

    import emojis from "../composables/emojis.json";

    export default {
        // props: ["emoji"],
        emits: ["insert"],
        setup(props){
            const categoriesSet = ref(new Set());
            const items = ref([]);
            const category2idx = ref({});
            const searchValue = ref("");
            let ri = 0;
            function makeItems(){
                let last = null;
                let row;
                let i = 0;
                category2idx.value = {};
                const _items = [];
                const sv = (searchValue.value || "").trim().toLowerCase();
                for(const e of emojis){
                    const cat = e.category;
                    categoriesSet.value.add(cat);
                    if(sv){
                        let pass = false;
                        if(e.description.includes(sv)){
                            pass = true;
                        }
                        else{
                            for(const a of [...e.aliases, ...e.tags]){
                                if(a.includes(sv)){
                                    pass = true;
                                    break;
                                }
                            }
                        }
                        if(!pass){
                            continue;
                        }

                    }
                    if(!last || last.category != cat){
                        if(row && row.emojis.length){
                            _items.push(row);
                            i++;
                        }
                        _items.push({
                            category: true,
                            label: cat,
                            key: `cat-${cat}`,
                        });
                        category2idx.value[cat] = i;
                        i++;
                        row = {emojis: [], label: cat, key: `row-${ri++}`};
                        // row.category = cat;
                    }

                    row.emojis.push(e);
                    if(row.emojis.length == 8){
                        _items.push(row)
                        i++;
                        row = {emojis: [], label: cat, key: `row-${ri++}`};
                        // row.category = cat;
                    }
                    last = e;
                }
                if(row && row.emojis.length){
                    _items.push(row);
                    i++;
                }

                items.value = _items;
            }

            makeItems();

            const cat2icon = {
                people: "sym_o_sentiment_satisfied",
                nature: "sym_o_pets",
                foods: "sym_o_lunch_dining",
                activity: "sym_o_sports_soccer",
                places: "sym_o_directions_car",
                objects: "sym_o_lightbulb",
                symbols: "sym_o_tag",
                flags: "sym_o_flag",
            }

            const categories = computed(function(){
                const res = [];
                for(const c of categoriesSet.value){
                    res.push({
                        label: c,
                        icon: cat2icon[c.toLowerCase()],
                    });
                }
                return res;
            });
            const category = ref(categories.value[0].label);

            const inView = new Map();
            const virtualScroll = ref(null);
            async function scroll(c){
                // console.log();
                virtualScroll.value.scrollTo(category2idx.value[c], 'start-force');
                await nextTick();
                inView.clear();
                category.value = c;
            }



            function updateVal(){
                const ivs = new Set(inView.values());
                for(const c of categories.value){
                    if(ivs.has(c.label)){
                        category.value = c.label;
                        break;
                    }
                }
            }

            function onIntersect(entry){

                if(entry.isIntersecting === true){
                    inView.set(entry.target.dataset.index, entry.target.dataset.category)
                    updateVal();
                }
                else {
                    inView.delete(entry.target.dataset.index);
                    // inView.delete(entry.target.dataset.category);
                    updateVal();
                }
            }

            const search = debounce(makeItems);

            return {
                items, categories, category, virtualScroll, scroll, onIntersect, searchValue, search, category2idx
            }


        }
    }
</script>
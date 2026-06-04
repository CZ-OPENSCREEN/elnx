<template>
    <q-input
        @focus="focus" @click="focus"
        @update:model-value="inputUpdate"
        :model-value="modelValue"
        @keydown.enter="enter"
        @keydown.up="move($event, -1)"
        @keydown.down="move($event, 1)"
        dense
    >
        <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
            <slot :name="slotName" v-bind="scope || {}"/>
        </template>

        <q-menu fit no-focus no-parent-event v-model="autocompleteMenu">
            <q-list v-bind="listProps">
                <slot name="result0" :search-query="searchedQuery" />
                <template v-for="r in resItems">
                    <slot name="result" :item="r.item" :label="r.label" :props="r.props">
                        <q-item v-bind="r.props">
                            <q-item-section>
                                {{r.label}}
                            </q-item-section>
                        </q-item>
                    </slot>
                </template>
            </q-list>
        </q-menu>
    </q-input>
</template>

<script>
    import {ref, toRefs, nextTick, computed} from "vue";
    import {debounce as debounceFc, Notify} from "quasar";

    export default {
        props: {
            search: {
                type: Function,
            },
            modelValue: {
                type: String,
                required: true,
            },
            itemProps: {
                type: Object,
                default(){
                    return {};
                }
            },
            listProps: {
                type: Object,
                default(){
                    return {};
                }
            },
            itemLabel: {
                type: [String, Function],
            },
            debounce: {
                type: Number,
                default: 500,
            }
        },
        emits: ["select", "confirm", "update:modelValue"],
        setup(props, {emit}){
            const {modelValue, search, itemProps, itemLabel, debounce} = toRefs(props);
            const results = ref([]);
            const searchedQuery = ref(null)
            const autocompleteMenu = ref(false);
            /** @type {Promise<any[]>} */
            let currentSearch;
            /** @type {AbortController | null} */
            let abort = null

            async function autocomplete(val){
                abort?.abort()
                abort = new AbortController()
                const signal = abort.signal
                try {
                    currentSearch = search.value(val, signal);
                    const res = await currentSearch;
                    if(signal.aborted){
                        return;
                    }
                    results.value = res ?? [];
                    searchedQuery.value = val
                    if(results.value.length > 0){
                        autocompleteMenu.value = true;
                    }
                    currentSearch = null;
                    focusedMouse.value.clear();
                } catch (e) {
                    if (signal.aborted) {
                        console.log("search aborted: ", e)
                    } else {
                        Notify.create({message: "Autocomplete failed: " + e, type: "warning"})
                    }
                }
            }

            const autocompleteDb = debounceFc(autocomplete, debounce.value);

            function inputUpdate(val){
                focusedIdx.value = null
                emit("update:modelValue", val);
                autocompleteDb(val);
            }

            async function enter(){
                if(focusedIdx.value !== null){
                    select(results.value[focusedIdx.value])
                }
                else{
                    autocompleteDb.cancel()
                    abort?.abort()
                    autocompleteMenu.value = false;
                    emit("confirm", results.value);
                }
            }

            let clickSelect = false;

            function focus(){
                if(clickSelect){
                    clickSelect = false
                }
                else{
                    autocompleteDb(modelValue.value);
                }
            }

            const focusedIdx = ref(null);
            const focusedMouse = ref(new Set());
            const focusedAll = computed(function(){
                const res = new Set([...focusedMouse.value, ]);
                if(focusedIdx.value !== null && focusedIdx.value < results.value.length){
                    res.add(results.value[focusedIdx.value]);
                }
                return res;
            });

            function move(evt, d){
                if(results.value.length){
                    evt.preventDefault();
                    let ci;
                    const tried = new Set();
                    if(focusedIdx.value === null){
                        ci = d == 1 ? 0 : results.value.length - 1;
                    }
                    else{
                        ci = focusedIdx.value + d;
                    }
                    for(;;){
                        if(ci < 0){
                            ci = results.value.length - 1;
                        }
                        else if(ci >= results.value.length){
                            ci = 0;
                        }
                        if(resItems.value[ci].props.clickable){
                            focusedIdx.value = ci;
                            break;
                        }
                        else if(tried.has(ci)){
                            focusedIdx.value = null;
                            break
                        }
                        tried.add(ci);
                        ci += d;
                    }
                }
            }

            function select(r){
                abort?.abort()
                autocompleteDb.cancel()
                autocompleteMenu.value = false;
                emit("select", r);
            }

            function getItemProps(res){
                return {
                    manualFocus: true,
                    onClick(evt){
                        clickSelect = true;
                        select(res);
                    },
                    onMouseenter(){
                        focusedMouse.value.add(res)
                    },
                    onMouseleave(){
                        focusedMouse.value.delete(res)
                    },
                    active: focusedAll.value.has(res),
                    focused: focusedAll.value.has(res),
                    clickable: res.clickable ?? true,
                    ...itemProps.value,
                }
            }

            const resItems = computed(function(){
                const res = [];
                for(const r of results.value){
                    let label;
                    if(itemLabel.value){
                        if(itemLabel.value.constructor === String){
                            label = r[itemLabel.value];
                        }
                        else{
                            label = itemLabel.value(r);
                        }
                    }
                    else{
                        label = r;
                    }
                    res.push({
                        item: r,
                        label,
                        props: getItemProps(r)
                    });
                }
                return res;
            });

            return {
                results, enter, focus, autocompleteMenu, focusedMouse,
                focusedAll, move, select, resItems, inputUpdate, searchedQuery
            }
        }
    }
</script>

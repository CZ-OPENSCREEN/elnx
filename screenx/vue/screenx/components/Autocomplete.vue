<template>
    <q-input
        @focus="focus" @click="focus"
        @update:model-value="inputUpdate"
        :model-value="modelValue"
        @keydown.enter="enter"
        @keydown.up="move($event, -1)"
        @keydown.down="move($event, 1)"
    >
        <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
            <slot :name="slotName" v-bind="scope || {}"/>
        </template>
        <q-menu no-focus no-parent-event v-model="autocompleteMenu" fit>
            <q-list v-bind="listProps">
                <template v-for="r in resItems" clickable>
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
    import {debounce as debounceFc} from "quasar";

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
            const autocompleteMenu = ref(false);
            let currentSearch;

            async function autocomplete(val){
                if(currentSearch){
                    currentSearch.cancelled = true;
                }
                currentSearch = search.value(val);
                const prom = currentSearch;
                const res = await prom;
                if(prom.cancelled){
                    return;
                }
                results.value = res || [];
                if(results.value.length > 0){
                    autocompleteMenu.value = true;
                }
                currentSearch = null;
                focusedMouse.value.clear();
            }

            const autocompleteDb = debounceFc(autocomplete);

            function inputUpdate(val){
                emit("update:modelValue", val);
                autocompleteDb(val);
            }

            async function enter(){
                if(focusedIdx.value != null){
                    select(results.value[focusedIdx.value])
                }
                else{
                    emit("confirm", results.value);
                }
            }

            let clickSelect = false;

            function focus(){
                if(clickSelect){
                    clickSelect = false
                }
                else{
                    autocomplete(modelValue.value);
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
                    if(focusedIdx.value === null){
                        focusedIdx.value = d == 1 ? 0 : results.value.length - 1;
                    }
                    else{
                        let nv = focusedIdx.value + d;
                        if(nv < 0 || nv >= results.value.length){
                            nv = null
                        }
                        focusedIdx.value = nv;
                    }
                }
            }

            function select(r){
                emit("select", r);
                autocompleteMenu.value = false;
            }

            function getItemProps(res){
                return {
                    manualFocus: true,
                    onClick(evt){
                        clickSelect = true;
                        autocompleteMenu.value = false;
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
                    clickable: true,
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
                focusedAll, move, select, resItems, inputUpdate,
            }
        }
    }
</script>
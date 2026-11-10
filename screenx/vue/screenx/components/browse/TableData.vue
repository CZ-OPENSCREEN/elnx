<template>
    <q-markup-table dense>
        <slot></slot>
        <thead>
            <tr>
                <td v-if="select" class="select">
                    <q-btn-group flat>
                        <q-btn @click="checkPage" icon="sym_o_check_box" dense>
                            <q-badge v-if="selCountBadge" floating color="primary">
                                {{selCountBadge}}
                                <q-tooltip v-if="selection.length > 99">{{selection.length}}</q-tooltip>
                            </q-badge>
                        </q-btn>
                        <q-btn-dropdown dense>
                            <q-list>
                                <q-item clickable v-close-popup @click="$emit('update:selection', [])">
                                    <q-item-section avatar>
                                        <q-icon name="sym_o_check_box_outline_blank"></q-icon>
                                    </q-item-section>
                                    <q-item-section>
                                        Unselect all
                                    </q-item-section>
                                </q-item>
                                <q-item clickable v-close-popup @click="checkAll(true)">
                                    <q-item-section avatar>
                                        <q-icon name="sym_o_add"></q-icon>
                                    </q-item-section>
                                    <q-item-section>
                                        Select filtered
                                        <q-tooltip>Add filtered items to selection</q-tooltip>
                                    </q-item-section>
                                </q-item>
                                <q-item clickable v-close-popup @click="checkAll(false)">
                                    <q-item-section avatar>
                                        <q-icon name="sym_o_done_all"></q-icon>
                                    </q-item-section>
                                    <q-item-section>
                                        Select only filtered
                                        <q-tooltip>Clear selection and selected filtered items</q-tooltip>
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </q-btn-dropdown>
                    </q-btn-group>
                </td>
                <td
                    :key="idx"
                    v-for="(c, idx) in columns"
                    :class="[c.sortName ? 'cursor-pointer' : '', c.name ? c.name : c.label.toLowerCase()]"
                    @click.prevent="headerClick(c)"
                >
                    {{c.label}}
                    <q-icon
                        v-if="c.sortName"
                        color="black"
                        :name="sortIcon(c.sortName)"
                    ></q-icon>
                </td>
            </tr>
        </thead>
        <tbody>
            <tr :key="obj.id" v-for="obj in objects" :class="rowClass" @click="$emit('row:click', obj)">
                <td v-if="select" class="select">
                    <q-checkbox
                        :val="obj.id"
                        :modelValue="selection"
                        @update:modelValue="$emit('update:selection', $event)"
                    ></q-checkbox>
                </td>
                <td :key="idx" v-for="(c, idx) in columns" :class="c.name ? c.name : c.label.toLowerCase()">
                    <slot :name="`col-${c.name}`" v-if="c.name" v-bind="{idx, col: c, object: obj}">
                        {{c.value(obj)}}
                    </slot>
                    <template v-else>
                        <div :class="{'text-short': shortenData && c.value(obj).length > shortenData}">
                            {{c.value(obj)}}
                        </div>
                    </template>

                </td>

            </tr>
        </tbody>
    </q-markup-table>
</template>

<style scoped>
    .text-short{
        max-width: 150px;
        overflow: hidden;
        text-overflow: ellipsis;
    }
</style>

<script>
    // import { EnhancedSet as ESet } from '@datastructures-js/set';

    export default {
        props: {
            cols: {
                type: Array,
                default(){
                    return [];
                }
            },
            labelCol: {
                type: Boolean,
                default: true
            },
            idCol: {
                type: Boolean,
                default: true
            },
            select: {
                type: Boolean,
                default: true,
            },
            selection: Array,
            sortBy: {},
            sortOrder: Boolean,
            objects: Array,
            ids: Array,
            filterMap: Object,
            rowClass: {
                default: "",
            },
            shortenData: {
                type: Number,
                default: 30
            }
        },
        emits: ["update:selection", "sort", "row:click"],
        methods: {
            checkPage(){
                // const selected = new ESet([...this.selection]);
                // const page = new ESet(this.objects.map(x=>x.id));
                const selected = new Set([...this.selection]);
                const page = new Set(this.objects.map(x=>x.id));
                if(page.intersection(selected).size){
                    this.$emit(
                        "update:selection",
                        [...selected].filter((v)=>!page.has(v)),
                    )
                }
                else{
                    for(const v of page){
                        selected.add(v);
                    }
                    this.$emit("update:selection", [...selected]);

                }
            },
            checkAll(add){
                const selected = new Set(add ? Object.values(this.selection) : []);
                for(const id of this.ids){
                    selected.add(id);
                }
                this.$emit("update:selection", [...selected]);
            },
            sortIcon(name){
                if(name == this.sortBy){
                    return `sym_o_arrow_${this.sortOrder ? 'downward' : 'upward'}`;
                }
                else{
                    return "sym_o_unfold_more";
                }
            },
            headerClick(col){
                if(col.sortName){
                    this.$emit('sort', col.sortName);
                }
            }
        },
        computed: {
            columns(){
                const cols = [];
                if(this.idCol){
                    cols.push({label: "ID", value: "id", sortName: "pk"});
                }
                if(this.labelCol){
                    cols.push({label: "Label", value: "_label"});
                }
                cols.push(...this.cols);
                const res = [];

                function valGetter(val){
                    return function(obj){
                        let res;
                        if(val){
                            if(val.constructor === Function){
                                res = val(obj);
                            }
                            else{
                                res = obj[val];
                            }
                            if(res && res.constructor === Object){
                                res = res._label;
                            }
                        }
                        return res || "";
                    }
                }

                for(const c of cols){
                    let label, value, sortName, name;
                    if(c.constructor === String){
                        value = valGetter(c);
                        name = c;
                        if(this.filterMap && this.filterMap[c]){
                            const filter = this.filterMap[c];
                            label = filter.label;
                            if(filter.sortable){
                                sortName = c;
                            }
                        }
                        else{
                            label = c;
                            // value = valGetter(c);
                        }
                    }
                    else{
                        label = c.label;
                        value = c.value;
                        name = c.name;
                        if(c.sortName){
                            sortName = c.sortName;
                        }
                        else if(this.filterMap[value]?.sortable){
                            sortName = value;
                        }
                        value = valGetter(value);
                    }
                    res.push({
                        label,
                        value,
                        sortName,
                        name,
                    });
                }
                return res;
            },
            selCountBadge(){
                let count = this.selection.length;
                if(count > 99){
                    count = "99+";
                }
                return count;
            },
        },
    }

</script>

<template>
    <div class="flex q-gutter-sm">
        <simple-filter-wrapper
            v-for="f in filters" :key="f.name"
            :name="f.name" :label="f.label" :type="f.type" :filter="filter(f.name)"
            @eval="filterUpdate"
        >
            <slot :name="`filter-${f.name}`"></slot>
        </simple-filter-wrapper>
    </div>
</template>

<script>
    import SimpleFilterWrapper from "./SimpleFilterWrapper.vue";
    import {extend} from "quasar";

    export default {
        components: {
            SimpleFilterWrapper
        },
        props: {
            "filters": Array,
            "modelValue": {
                type: Object,
                default(){
                    return {};
                }
            }
        },
        emits: ["update:modelValue"],
        data(){
            const filterValues = {};
            // for(const f of this.filters){
            //     filterValues[f.name] = extend(true, {}, f);
            // }
            extend(true, filterValues, this.modelValue);
            return {
                filterValues,
            }
        },
        computed: {
            filterMap(){
                const res = {};
                for(const f of this.filters){
                    res[f.name] = f;
                }
                return res;
            }
        },
        methods: {
            filter(name){
                const res = extend(true, {}, this.filterMap[name], {value: this.filterValues[name] ?? null});
                return res;
            },
            filterUpdate(name, val){
                if(val !== null){
                    this.filterValues[name] = val;
                }
                else{
                    delete this.filterValues[name];
                }
                this.$emit("update:modelValue", this.filterValues);
            }
        }

    }
</script>

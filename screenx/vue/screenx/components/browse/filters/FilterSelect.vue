<template>
    <div>
        <slot></slot>
        <q-select
            :label="filter.label"
            use-input
            :options="options"
            @filter="filterFn"
            @blur="blurFn"
            v-model="value"
            :loading="loading"
            :input-debounce="optionsLocal && optionsLocal.length ? 0 : 300"
            dense
            :disable="isNull"
            autofocus
            use-chips
            :multiple="true"
            options-dense
            options-selected-class="text-accent"
            @new-value="enter"
            ref="select"
        >
            <template v-if="filter.null" #before>
                <q-btn
                    dense
                    @click="nullClick"
                    flat
                    icon="fa fa-empty-set"
                    :style="`opacity: ${isNull ? 1 : 0.3};`"
                >
                    <q-tooltip>
                        NULL
                    </q-tooltip>
                </q-btn>
            </template>
            <template #selected-item="{opt, index, removeAtIndex}">
                <q-chip dense removable @remove="removeAtIndex(index)" style="max-width: 100%; min-width: 0">
                    <div class="ellipsis" style="min-width: 0">
                        {{ opt.label }}
                        <q-tooltip v-if="opt.label && opt.label.length > 20">{{ opt.label }}</q-tooltip>
                    </div>
                </q-chip>
            </template>
            <template #no-option>
                <q-item>
                    <q-item-section>
                        {{nooptsMsg}}
                    </q-item-section>
                </q-item>
            </template>
            <template #append v-if="overflow">
                + {{totalCount - options.length}}
            </template>
            <!-- <template v-slot:selected-item="items">
                {{ items }}
            </template> -->
        </q-select>
    </div>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs, watch} from "vue";
    import {modelAutocomplete} from "@screenx/core/composables/autocomplete.js";
    import {urls} from "@screenx/core/utils.js";

    export default{
        props: {
            filter: Object,
        },
        emits: ["eval"],
        setup(props){
            const {filter} = toRefs(props);
            let choices;
            if(filter.value.choices){
                const ch = [];
                let chs = filter.value.choices;
                if(typeof chs == "function"){
                    chs = chs();
                }
                for(const [value, label] of chs){
                    ch.push({value, label});
                }
                choices = ref(ch);
            }
            const {
                options, filter: filterOpts, overflow, totalCount, optionsLocal, refreshLocalOptions
            } = modelAutocomplete(
                ref(filter.value.model),
                // ref(filter.value.modelAutocomplete),
                choices, null, null, false, null, null,
                filter.value.natural_key || false

            );
            refreshLocalOptions();
            return {
                select: ref(null),
                options, filterOpts, overflow, totalCount, optionsLocal
            }
        },
        data(){
            return {
                // value: true means, that the value was initially set, but the actual value will be
                // assigned as soon as the server provides the full option and first eval event will
                // not be emitted
                value: this.filter.value ? true : [],
                nooptsMsg: "",
                loading: false,
                cleared: false,
                isNull: this.filter.value && this.filter.value.value === null,
            }
        },
        methods: {
            enter(){
                this.select.toggleOption(this.options[0]);
            },
            async filterFn(val, update, abort){
                this.nooptsMsg = "";
                if(this.optionsLocal){
                    update(()=>{
                        this.filterOpts(val);
                    });
                }
                else{
                    this.overflow = false;
                    if(!val){
                        abort();
                    }
                    else if(val.length < 2){
                        this.nooptsMsg = "Type at least 2 characters";
                        update(()=>{
                            this.options = [];
                        });
                    }
                    else{
                        // this.nooptsMsg = "No results found";
                        this.loading = true;
                        await this.filterOpts(val);
                        this.loading = false;
                        await update();
                        if(this.options.length == 0){
                            this.nooptsMsg = "No results found";
                        }
                    }
                }
            },
            blurFn(){
                if(this.cleared && !this.value){
                    this.$emit("eval", null);
                }
                this.select.updateInputValue("", false);
                this.cleared = false;
            },
            nullClick(){
                this.isNull = !this.isNull;
                let emit;
                if(this.isNull){
                    emit = {
                        value: null,
                    }
                }
                else{
                    if(this.value && this.value.value && this.value.value.length){

                        emit = {
                            value: this.value.value,
                        }
                    }
                    else{
                        emit = null;
                    }
                }

                this.$emit("eval", emit);

            }
        },
        watch: {
            value(nu, old){
                if(nu){
                    if(old !== true){
                        this.$emit("eval", nu.length ? {
                            value: nu.map(x=>x.value),
                        } : null);
                    }
                }
                else{
                    this.cleared = true;
                }
                // this.$emit("update:modelValue", this.value);
            }
        },
        async mounted(){
            const fval = this.filter.value;

            if(fval && fval.value && fval.value.constructor === Array){
                // Get proper value if value is set - from local options or from server
                const val = new Set([...fval.value.map(v=>String(v))]);
                if(this.optionsLocal && this.optionsLocal.length){
                    const res = [];
                    for(const ol of this.optionsLocal){
                        if(val.has(String(ol.value))){
                            res.push(ol);
                        }
                    }
                    this.value = res;
                }
                else{
                    const params = {
                        model: this.filter.model,
                    };
                    const nk = this.filter.natural_key
                    params[nk ? "nk" : "pk"] = [...val]

                    const req = await axios.get(
                        (this.filter.modelAutocomplete) || (await urls("model-autocomplete")),
                        {
                            params,
                        }
                    );

                    this.value = req.data.results.map(r=>{
                        return {
                            value: r[nk ? "_natural_key" : "pk"],
                            label: r._label,
                        }
                    });
                }
            }
            else{
                this.value = [];
            }

        }

    }
</script>

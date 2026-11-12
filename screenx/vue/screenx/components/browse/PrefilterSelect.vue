<template>
    <q-select
        v-if="prefilterCustomOptions.length > 0 || user"
        class="q-pa-sm prefilters"
        multiple
        outlined
        dense
        :options="prefilterCustomOptions"
        :modelValue="prefiltersModel"
        @update:modelValue="prefilterSelect"
        use-chips
        options-selected-class="text-accent"
        :label="prefilterCustomOptions.length == 0 ? 'Do you want to create your own filter?' : 'Prefilters and custom filters'"
        ref="prefRef" v-bind="browseCfg.customFilterProps || {}"
    >
        <template v-slot:no-option>
            <q-item>
                <q-item-section class="text-grey">
                  First, select at least one filter, then save it as a custom filter.
                </q-item-section>
            </q-item>
        </template>
        <template #selected-item="{opt, index, removeAtIndex}">
            <q-chip dense removable @remove="removeAtIndex(index)" style="max-width: 100%; min-width: 0">
                {{opt.value.label}}
                <q-tooltip v-if="opt.value.description">{{opt.value.description}}</q-tooltip>
            </q-chip>
        </template>
        <template v-slot:option="scope">
            <q-item v-bind="scope.itemProps" v-if="scope.opt.group" :clickable="false" class="bg-primary text-white">
                <q-item-section>
                    {{scope.opt.group}}
                </q-item-section>
            </q-item>
            <q-item v-bind="scope.itemProps" v-else-if="scope.opt.label">
                <q-item-section>
                    {{scope.opt.label}}
                </q-item-section>
            </q-item>
            <q-item v-bind="scope.itemProps" v-else-if="scope.opt.name">
                <q-item-section>
                  <q-item-label v-html="scope.opt.name" />
                </q-item-section>
                <q-item-section side>
                    <q-btn icon="sym_o_delete" flat size="sm" v-on:click.stop="deleteCustomFilter(scope.opt);" />
                </q-item-section>
            </q-item>
        </template>

        <template #after v-if="hasFilters">
            <custom-filters :color="browseCfg.customFilterButtonColor" :cfg="cfg" :filters="filters" v-model:custom-filters="customFilterList"></custom-filters>
        </template>
    </q-select>
</template>

<script setup>
    import {ref, computed, toRefs, inject} from "vue";
    import axios from "axios";
    import {hasKey} from "../../utils.js";
    import {prepareFilter} from "./composables/filterList.js";
    import customFilters from "./composables/customFilters.js";
    import CustomFilters from "../CustomFilters.vue";

    const props = defineProps({
        cfg: Object,
        modelValue: {
            type: Array,
        },
        prefiltersOptions: {
            type: Array,
            default: () => [],
        },
        customFilters: {
            type: Array,
            default: () => [],
        },
        filters: {
            type: Array,
            default: () => [],
        },
        browseCfg: {
            type: Object,
            default: () => ({}),
        },
    });

    const emit = defineEmits(["update:modelValue", "update:customFilters", "filtersChanged"]);

    const {cfg, prefiltersOptions, filters} = toRefs(props);
    const user = inject("user");

    const prefiltersModel = computed({
        get: () => props.modelValue,
        set: (val) => emit("update:modelValue", val),
    });

    const customFilterList = computed({
        get: () => props.customFilters,
        set: (val) => emit("update:customFilters", val),
    });

    const {deleteCustomFilter, prefilterCustomOptions} = customFilters(cfg, customFilterList, prefiltersOptions);

    const prefRef = ref(null);

    const hasFilters = computed(function(){
        return filters.value.filter(f=>hasKey(f,'id')).length > 0;
    });

    async function useCustomFilter(customFilter){
        const res = await axios.get(cfg.value.urls.getFilters, {
            params: {
                action: "filter",
                filters: JSON.stringify(customFilter.filters),
            }
        });

        emit("filtersChanged", [...filters.value, ...res.data.filters.map(f => prepareFilter(f))]);
    }

    function prefilterSelect(array) {
        const prefSel = [];
        for (const value of array) {
            if (hasKey(value, "value") && hasKey(value.value, "active")) {
                prefSel.push(value);
            } else {
                useCustomFilter(value);
            }
        }
        prefiltersModel.value = prefSel;
        prefRef.value.hidePopup();
    }
</script>

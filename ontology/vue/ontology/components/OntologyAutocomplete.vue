<template>
    <q-select
        use-input :options="ontOpt" @filter="searchOntology" multiple use-chips :option-label="ontologyLabel"
        v-bind="$attrs" :model-value="modelValue" @update:model-value="$emit('update:modelValue', $event)"
        :readonly="readonly"
    >

        <template #prepend v-if="allBtn">
            <q-btn flat icon="fa fa-list" @click="dialog=true">
                <q-tooltip>See all ontologies</q-tooltip>
            </q-btn>
        </template>
        <template #option="scope">
            <q-item v-bind="scope.itemProps">
                <q-item-section>
                    <q-item-label>{{scope.opt.label}}</q-item-label>
                </q-item-section>
            </q-item>
        </template>

        <template #selected-item="{opt, index, removeAtIndex}">
            <q-chip
                dense @remove="removeAtIndex(index)"
                :removable="!readonly"
            >
                <div class="ellipsis">
                    <a @click.stop="$emit('click', $event)" class="onta" :href="ontoHref(opt)" target="_blank">{{ontologyLabel(opt)}}</a>
                </div>
            </q-chip>
        </template>
    </q-select>

    <q-dialog v-model="dialog" full-width full-height persistent>
        <q-card>
            <dialog-header>Select ontologies</dialog-header>
            <q-card-section>
                <ontology-list :selection-disabled="readonly" :selected-ids="selected" @update:selected-ids="updateSelected" flat></ontology-list>
            </q-card-section>
        </q-card>
    </q-dialog>
</template>

<style scoped>
    .onta{
        text-decoration: none;
    }
</style>

<script>
    import {ref, toRefs, computed} from "vue";
    import axios from "axios";
    import {urls} from "@screenx/core/utils.js";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";

    import {serviceOntologyHref, ontologyLabels} from "./composables.js";
    import OntologyList from "./OntologyList.vue";


    export default {
        components: {OntologyList, DialogHeader},
        props: {
            modelValue: {
                type: Array,
            },
            allBtn: {
                type: Boolean,
                default: false,
            },
            readonly: {
                type: Boolean,
                default: false,
            },
        },
        emits: ["update:modelValue"],
        setup(props, {emit}){
            const ontOpt = ref([]);
            const {modelValue} = toRefs(props);

            async function searchOntology(val, update, abort){
                if(val.trim().length  < 1){
                    abort();
                    return;
                }
                const resp = await axios.get(await urls("ontology:ols-ontology-search"), {
                    params: {
                        q: val
                    }
                });
                update(()=>{
                    ontOpt.value = resp.data.results;
                });
            }

            function ontoHref(opt){
                return serviceOntologyHref(opt);
            }

            function ontologyLabel(opt){
                if(opt.constructor !== String){
                    opt = opt.value;
                }
                return ontologyLabels.get(opt)?.title;
            }

            const dialog = ref(false);
            const selected = computed(function(){
                return modelValue.value.map(x=>x.value || x);
            });
            function updateSelected(val){
                const res = [];
                for(const v of val){
                    const ont = ontologyLabels.get(v);
                    const val = {
                        value: v,
                        service: ont.service,
                        label: ont.title,
                    };
                    res.push(val);
                }
                emit("update:modelValue", res);
            }

            return {
                ontOpt, searchOntology, ontoHref, ontologyLabel, dialog, selected, updateSelected
            }

        }
    }
</script>

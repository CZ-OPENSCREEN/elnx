<template>
    <tag-widget v-bind="$attrs" :model-value="modelValue" bottom-slots :disable="disable" hide-bottom-space>
        <template #selected-item="{opt, index, removeAtIndex}">
            <q-chip
                :color="opt.remove ? 'negative' : 'positive'"
                @click.prevent.stop="opt.remove = !opt.remove"
                clickable removable @remove="removeAtIndex(index)"
                :label="opt.name"
            >
                <q-tooltip>{{opt.remove ? 'Remove' : 'Add'}}</q-tooltip>
            </q-chip>
        </template>
        <template v-if="!disable" #hint>
            <q-chip
                clickable size="sm" v-for="s in suggestions" :label="`${s.name}: ${s.count}x`" :key="s"
                @click="sgClick(s)"
            />
        </template>
    </tag-widget>
    <div>
    </div>
    <input type="hidden" :name="name" :value="value" v-if="!disable">
</template>

<script>
import {computed, toRefs, ref} from "vue";
import axios from "axios";
import {Cookies} from "quasar";

import {urls} from "@screenx/core/utils.js";

import TagWidget from "./TagWidget.vue";

export default {
    components: {TagWidget},
    props: ["name", "modelValue", "ids", "disable"],
    setup(props, {attrs}){
        const {modelValue, ids} = toRefs(props);
        const value = computed(()=>{
            const res = [];
            for(const mv of modelValue.value){
                const r = {
                    name: mv.name
                };
                if(mv.remove){
                    r.remove = true;
                }
                res.push(r)
            }
            return JSON.stringify(res);
        });

        const url = ref("");
        const suggestions = ref([]);

        urls("tags").then(u=>{
            url.value = u;
            const fd = new FormData();
            fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
            fd.set("model", attrs.model);
            fd.set("ids", JSON.stringify(ids.value))
            axios.post(u, fd).then(({data})=>{
                suggestions.value.push(...data.tags);
            });
        });

        function sgClick(s){
            for(const v of modelValue.value){
                if(v.name == s.name){
                    return;
                }
            }
            attrs["onUpdate:modelValue"]([...modelValue.value, s]);
        }

        return {
            value, suggestions, sgClick
        }
    },
}
    
</script>
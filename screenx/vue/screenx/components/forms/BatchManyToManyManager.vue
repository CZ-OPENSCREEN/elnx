<template>
    <model-autocomplete :modelValue="modelValue" @update:modelValue="passUpdate" v-bind="$attrs" :disable="disable">
        <template #selected-item="{opt, index, removeAtIndex}">
            <q-chip
                :color="opt.remove ? 'negative' : 'positive'"
                @click.prevent.stop="opt.remove = !opt.remove"
                clickable removable @remove="removeAtIndex(index)"
                :label="opt.label"
            >
                <q-tooltip>{{opt.remove ? 'Remove' : 'Add'}}</q-tooltip>
            </q-chip>
        </template>
    </model-autocomplete>
    <input type="hidden" :name="name" :value="value" v-if="!disable">
</template>

<script>
    import ModelAutocomplete from "./ModelAutocomplete.vue";

    export default {
        components: {ModelAutocomplete},
        props: ["name", "modelValue", "disable"],
        computed: {
            value(){
                const res = [];
                for(const mv of this.modelValue){
                    const r = {
                        value: mv.value
                    };
                    if(mv.remove){
                        r.remove = true;
                    }
                    res.push(r)
                }
                return JSON.stringify(res);
            },
            passUpdate(){
                return this.$attrs["onUpdate:modelValue"];
            },
        },
    }
    
</script>
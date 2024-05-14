<template>
    <div class="flex">
        <input type="hidden" :name="fields.num.name" :value="index + 1">
        <q-input v-bind="fields.name"></q-input>
        <q-input v-bind="fields.label"></q-input>
        <q-select v-bind="fields.status"></q-select>
        <q-toggle v-bind="fields.many"></q-toggle>
    </div>
</template>

<script>
    import {toRefs} from "vue";

    export default {
        props: ["cfg", "index"],
        setup(props){
            const {cfg, index} = toRefs(props);
            const {fieldsCfg} = cfg.value.formCfg(index.value);
            return {
                fields: fieldsCfg
            }
        }
    }
</script>
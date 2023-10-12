<template>
    <screenx-template>
        <template #page>
            <template  v-if="projects">
                <q-list v-for="p in projects">
                    <q-item tag="a" :href="p.notebook_url">
                        <q-item-section>
                            {{p.name}}
                        </q-item-section>
                    </q-item>
                </q-list>
            </template>
            <notebook v-bind="$attrs" v-else></notebook>
        </template>
    </screenx-template>
</template>

<script>
    import ScreenxTemplate from "/src/ScreenxTemplate";
    
    import Notebook from "./components/Notebook";

    export default {
        props: ["projects"],
        components: {Notebook, ScreenxTemplate},
        inheritAttrs: false,
    }
</script>

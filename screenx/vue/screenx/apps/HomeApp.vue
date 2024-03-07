<template>
    <screenx-template>
        <template #page={navs}>
            <div class="sx-container d-grid grid-col-2 grid-md-col-4 q-py-lg" id="page-menu">
                <sx-autocomplete
                    label="Test yo" :search="search" v-model="val"
                    :item-props="{activeClass: 'text-accent', dense: true}"
                    :list-props="{bordered: true, separator: true}"
                    :item-label="label" @select="val=$event"
                >
                    <template #result="{props, label}">
                        <q-item v-bind="props">
                            <q-item-section avatar>
                                <q-icon name="fa fa-train"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                {{label}}
                            </q-item-section>
                        </q-item>
                    </template>
                </sx-autocomplete>
                <a
                    :key="n.label"
                    v-for="n in navs"
                    :href="n.href"
                    class="q-pa-lg q-ma-sm menu-button"
                >
                <img class="icon tile-icon" :src="n.icon_path" alt="" v-if="n.icon_path">
                <q-icon size="80px" class="tile-icon" :name="n.icon" :style="n.style" v-else></q-icon>
                {{ n.label }}</a>
            </div>
        </template>
    </screenx-template>
</template>

<style scoped>
    .menu-button{
        background-color: var(--q-dark);
        color: white;
        display: flex;
        align-items: center;
        flex-direction: column;
        text-decoration: none;
        border-radius: 2px;
        transition: .2s;
        font-size: 0.8rem;
        font-weight: 600;
        justify-content: center;
        text-transform: uppercase;
    }

    .menu-button:hover{
        background-color: black;
    }

    .menu-button .tile-icon{
        height: 80px;
        margin-bottom: 1rem;
    }
</style>

<script>
    import {ref} from "vue";
    import SxAutocomplete from "@screenx/core/components/Autocomplete";
    export default {
        components: {
            SxAutocomplete,
        },
        setup(){
            function search(val){
                const res = new Promise(function(resolve){
                    setTimeout(function(){
                        resolve(["a", "b", "c"]);
                    }, 300);
                });
                return res;
            }

            const val = ref("");
            function label(r){
                return `Nasrat ${r}`;
            }

            return {search, val, label}
        }
    }
</script>
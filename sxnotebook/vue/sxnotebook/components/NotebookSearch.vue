<template>
    <div>
        <q-input label="ELN search" dense rounded outlined @keydown.enter="search" v-model="model">
            <template #append>
                <q-icon name="fa fa-search"></q-icon>
            </template>
        </q-input>
        <q-dialog :model-value="results!==null" @hide="results=null" full-height full-width>
            <q-card>
                <dialog-header>Search results</dialog-header>
                <q-card-section>
                    <q-timeline id="search-results-timeline" color="accent" class="q-mt-lg q-px-md">
                        <q-timeline-entry
                            v-for="r in results"
                            :title="r.label"
                            icon="far fa-text"
                        >  
                            <template #subtitle>
                                {{new Date(r.record_created).toLocaleString()}}
                                <template v-if="!r.latest">
                                    Version from: {{new Date(r.created).toLocaleString()}}
                                </template>
                            </template>
                            <div>
                                <p v-for="m in r.matches" v-html="hl(m, r.query)"></p>
                            </div>
                        </q-timeline-entry>
                    </q-timeline>
                </q-card-section>
            </q-card>   
        </q-dialog>
    </div>
</template>

<style>
    #search-results-timeline .highlight{
        background-color: yellow;
    }
</style>

<script>
    import {ref, toRefs} from "vue";
    import {Notify} from "quasar";
    import axios from "axios";
    import {urls, highlight} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";

    export default {
        props: ["project", "collection"],
        components: {DialogHeader},
        setup(props){
            const {project, collection} = toRefs(props);
            const model = ref("");
            const results = ref(null);

            async function search(){
                const val = model.value;
                if(val && val.length > 1){
                    const res = (await axios(
                        await urls("notebook:search"), {
                            params: {
                                project: project.value.pk,
                                collection: collection.value?.pk,
                                q: val,
                            }
                        }
                    )).data.result;
                    if(res.length){
                        results.value = res;
                    }
                    else{
                        Notify.create({
                            message: "No results",
                            type: "info",
                        });
                    }
                }
            }

            function hl(m, query){
                return highlight(m, query);
            }

            return {
                model, search, results, hl
            }
        }
    }
</script>
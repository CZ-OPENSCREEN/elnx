<template>
    <div ref="el">
        <form ref="htmlForm" @submit.prevent="submit" class="form bg-white">
            <div class="row">
                <component
                    class="col-12 col-md-6 col-lg"
                    v-for="f in baseFields" :key="f"
                    :is="fieldType(f)" v-bind="fieldCfg(f)"
                />
            </div>
            <div v-if="extra" class="q-mt-lg">
                <div class="row">
                    <component
                        class="col-12 col-md-6 col-lg"
                        v-for="f in extraFields" :key="f"
                        :is="fieldType(f)" v-bind="fieldCfg(f)"
                    />
                </div>
            </div>
            <div class="q-gutter-md q-mt-lg">
                <q-btn :loading="loading" type="submit" color="accent" label="submit" icon="fa fa-search"></q-btn>
                <q-btn
                    :label="`${extra ? 'Less' : 'More'} fields`" @click="extra=!extra" color="primary"
                    :icon="`fa fa-chevron-double-${extra ? 'up' : 'down'}`"
                ></q-btn>
                <q-btn @click="reset" label="Reset" icon="fa fa-trash" color="primary"></q-btn>
            </div>
        </form>
        <template v-if="results">
            <div class="q-mt-md" v-if="results.length">
                <q-markup-table flat separator="horizontal">
                    <thead>
                        <tr>
                            <th
                                :key="h" class="text-left"
                                v-for="h in ['Accession', 'Protein', 'Gene', 'Organism', 'Action']"
                            >{{h}}</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="r in results" :key="r.accessions[0]">
                            <td>
                                <a :href="`https://www.uniprot.org/uniprot/${r.accessions[0]}`">{{r.accessions[0]}}</a>
                            </td>
                            <td>{{r.protein.fullName || r.protein.shortName }}</td>
                            <td>{{r.gene?.name || '-'}}</td>
                            <td>{{r.organism?.scientific || r.organism?.common || '-'}}</td>
                            <td>
                                <q-btn
                                    v-if="accessionSet.has(r.accessions[0])" class="action-button"
                                    label="remove" @click="$emit('remove', r.accessions[0])"  color="secondary"
                                ></q-btn>
                                <q-btn
                                    v-else class="action-button"
                                    label="Add" @click="$emit('add', r)" color="primary"
                                ></q-btn>
                            </td>
                        </tr>
                    </tbody>
                </q-markup-table>
                <div class="load-more relative-position" ref="loader" v-scroll="handleScroll">
                    <q-inner-loading
                        :showing="loadingMore"
                        label="Loading more..."
                        style="max-width: 150px;"
                    />
                </div>
            </div>
            <q-banner class="bg-info text-white q-mt-lg" v-else-if="!loading">
                <template #avatar>
                    <q-icon name="fa fa-info-circle"></q-icon>
                </template>
                No results
            </q-banner>
        </template>
    </div>
</template>

<style scoped>
    .load-more{
        height: 50px;
    }

    .action-button{
        width: 150px;
    }

    .screen--xl .form, .screen--lg .form{
        position: sticky;
        top: 50px;
        z-index: 100;
    }
</style>

<script>
    import {toRefs, ref, onMounted, onUnmounted, watch, nextTick} from "vue";
    import {form} from "@maddogcz/djangoforms";
    import {QInput, QSelect, debounce, scroll, Notify, Cookies} from "quasar";
    const {getScrollTarget} = scroll;
    import axios from "axios";

    const size = 100;

    export default {
        props: ["searchForm", "accessions", "url"],
        emits: ["add", "remove"],
        components: {
            QInput, QSelect,
        },
        setup(props, attrs){
            const {searchForm, url} = toRefs(props);
            const {data, errors, getErrors, fieldType, fieldCfg} = form(searchForm);
            let initData;
            if(form.initData){
                initData = form.initData;
            }
            else{
                initData = {...data.value};
                form.initData = initData;
            }

            function reset(){
                data.value = {...initData};
                errors.value = getErrors();
            }

            const loader = ref(null);


            const scrollTarget = ref(null);
            const htmlForm = ref(null);
            const el = ref(null);
            const lastRequest = ref(null);
            const results = ref(null);
            const loadingMore = ref(false);
            const loading = ref(false);
            const isMore = ref(true);

            onMounted(()=>{
                scrollTarget.value = getScrollTarget(el.value);
            });


            const extra = ref(false);

            function handleScroll(info){
                const st = scrollTarget.value.getBoundingClientRect();
                const ld = loader.value.getBoundingClientRect();
                if(ld.top <= st.bottom){
                    if(isMore.value && !loadingMore.value){
                        loadMore();
                    }
                }
            }

            async function loadData(fd){
                try{
                    const res = (await axios.post(url.value, fd)).data;
                    if(res.results){
                        if(res.results.length < size){
                            isMore.value = false;
                        }
                        results.value.push(...res.results);
                    }
                    else if(res.error){
                        Notify.create({
                            message: res.error,
                            type: "negative"
                        });
                    }
                    else if(res.form){
                        errors.value = getErrors(res.form.errors);
                    }
                }
                catch(e){
                    console.log(e);
                    Notify.create({
                        message: "An unexpected error occured",
                        type: "negative"
                    });
                }
            }

            async function submit(){
                results.value = [];
                isMore.value = true;
                const fd = new FormData(htmlForm.value);
                lastRequest.value = fd;
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("size", size);
                loading.value = true;
                await loadData(fd);
                loading.value = false;
            }

            async function loadMore(){
                lastRequest.value.set("offset", results.value.length);
                loadingMore.value = true;
                await loadData(lastRequest.value);
                loadingMore.value = false;
            }

            return {
                data, fieldType, fieldCfg, form: searchForm, reset, extra,
                htmlForm, loader, el,
                handleScroll: debounce(handleScroll), lastRequest,
                results, loadingMore, submit, loading
            }
        },
        data(){
            return {
                baseFields: ["accession", "gene", "protein", "organism", "isoform"],
                extraFields: ["keywords", "goterms", "reviewed", "ec", "taxid", "pubmed", "seqLength"],
            }
        },
        computed: {
            accessionSet(){
                return new Set(this.accessions);
            },
        }
    }
</script>
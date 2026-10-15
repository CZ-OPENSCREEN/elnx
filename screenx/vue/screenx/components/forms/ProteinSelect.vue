<template>
    <span>
        
        <input type="hidden" :name="name" :value="value">
        <q-select
            use-input
            multiple
            :model-value="modelValue"
            @update:model-value="updateModelValue"
            @new-value="createValue"
            v-bind="$attrs"
            option-label="accession"
            option-value="accession"
            hide-dropdown-icon
        >
            <template #prepend>
                <q-btn @click.stop.prevent="openSearch" flat icon="sym_o_genetics">
                    <q-tooltip>Search UniProt for proteins</q-tooltip>
                </q-btn>
            </template>
            <template #selected-item="{opt, index, removeAtIndex}">
                <q-chip
                    :color="opt.name ? null : 'warning'"
                    removable @remove="na ? na=!na : removeAtIndex(index)"

                >
                    <a :href="`https://www.uniprot.org/uniprot/${opt.accession}`" v-if="opt.name">{{opt.accession}}</a>
                    <span v-else>{{opt.accession}}</span>
                    <q-tooltip v-if="opt.name">
                        <div >Name: {{opt.name}}</div>
                        <div v-if="opt.organism_name">Organism: {{opt.organism_name}}</div>
                        <div v-if="opt.gene_name">Gene: {{opt.gene_name}}</div>
                    </q-tooltip>
                    <q-tooltip v-else>
                        Not found in UniProt
                    </q-tooltip>
                </q-chip>
            </template>
        </q-select>

        <q-dialog v-model="searchOpen" full-width full-height>
            <q-card class="scroll">
                <dialog-header>Uniprot search</dialog-header>
                <q-card-section>
                    <uniprot-search
                        :search-form="searchForm" :accessions="accessions"
                        @add="add" @remove="remove" :url="url"
                    ></uniprot-search>
                </q-card-section>
            </q-card>
        </q-dialog>
    </span>
</template>

<script>
    import UniprotSearch from "./UniprotSearch.vue";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import axios from "axios";

    const uniprot_pattern = /[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2}/;

    export default {
        components: {
            UniprotSearch,
            DialogHeader,
        },
        props: ["name", "modelValue", "onUpdate:modelValue", "url"],
        computed: {
            updateModelValue(){
                return this["onUpdate:modelValue"];
            },
            value(){
                return JSON.stringify(this.modelValue);
            },
            accessions(){
                return this.modelValue.map(x=>x.accession);
            },
            accSet(){
                return new Set(this.accessions);
            }
        },
        data(){
            return {
                searchForm: null,
                searchOpen: false,
            }
        },
        methods: {
            async createValue(val){
                const accessions = [];
                const toSearch = [];
                for(const acc of val.split(/[, ]+/)){
                    if(acc && !this.accSet.has(acc)){
                        accessions.push(acc);
                        if(acc.match(uniprot_pattern)){
                            toSearch.push(acc);
                        }
                    }
                }

                const res = {};
                if(toSearch.length){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", this.$q.cookies.get("csrftoken"));
                    fd.set("accession", toSearch.join(","));
                    const resp = (await axios.post(this.url, fd)).data;
                    if(resp.error){
                        this.$q.notify({
                            message: resp.error,
                            type: "negative",
                        });
                        return;
                    }
                    for(const r of resp.results){
                        res[r.accessions[0]] = r;
                    }
                }

                const modelUpdate = [];
                for(const acc of accessions){
                    const prot = res[acc];
                    if(prot){
                        modelUpdate.push(this.processProtein(prot));
                    }
                    else{
                        modelUpdate.push({accession: acc});
                    }
                }

                if(modelUpdate.length){
                    this.updateModelValue([...this.modelValue, ...modelUpdate]);
                }
            },
            async openSearch(){
                if(this.searchForm){
                    this.searchOpen = true;
                }
                else{
                    const resp = await axios.get(this.url);
                    this.searchForm = resp.data.form;
                    this.searchOpen = true;
                }
            },
            processProtein(prot){
                return {
                    accession: prot.accessions[0],
                    name: prot.protein?.fullName || prot.protein?.shortName,
                    gene_name: prot.gene?.name,
                    organism_name: prot.organism?.scientific,
                    organism_tax_iri: prot.organism?.iri,
                    organism_tax_id: prot.organism?.tax_id
                }
            },
            add(prot){
                this.updateModelValue([...this.modelValue, this.processProtein(prot)]);
            },
            remove(accession){
                this.updateModelValue(
                    this.modelValue.filter(x=>x.accession != accession)
                );  
            }
        },
        mounted(){
            if(this.modelValue && this.modelValue.constructor === String){
                this.updateModelValue(JSON.parse(this.modelValue));
            }
        }
    }
</script>
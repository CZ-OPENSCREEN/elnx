<template>
    <q-btn icon="far fa-save" flat @click="dialog = true;" v-bind="$attrs">
        <q-tooltip>
          Save current set of filters as custom filter
        </q-tooltip>
    </q-btn>
    <q-dialog v-model="dialog" persistent @hide="name=''">
      <q-card style="min-width: 350px">
        <q-card-section>
          <div class="text-h6">Custom filter</div>
        </q-card-section>

        <q-card-section class="q-pt-none">
            <sx-autocomplete
                dense v-model="name" @select="name=$event.name" label="Filter set name"
                :search="search" item-label="name" @confirm="save" counter :maxlength="64"
            >
            </sx-autocomplete>
        </q-card-section>

        <q-card-actions align="right" class="text-primary">
          <q-btn flat label="Cancel" v-close-popup />
          <q-btn flat
            :label="OKLabel"
            @click="save()"
            :disable="!name.trim()"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
</template>

<script>
    import {ref, toRefs, computed} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";
    import {hasKey} from "@screenx/core/utils.js";
    import SxAutocomplete from "./Autocomplete.vue";

    export default {
        props: ["filters", "customFilters", "cfg"],
        emits: ["update:customFilters"],
        components: {SxAutocomplete},
        setup(props, {emit}){
            const {filters, customFilters, cfg} = toRefs(props);
            // const customFilterList = ref([]);
            const name = ref("");
            const dialog = ref(false);
            async function search(val){
                let res = [...customFilters.value];
                if(val){
                    res = res.filter(f=>f.name.includes(val));
                }
                return res;
            }

            async function save() {
                if(!name.value.trim()){
                    return;
                }
                const fs = [];
                for (const f of filters.value.filter((x)=>hasKey(x,"id"))) {
                    const {name, value, bool} = f;
                    fs.push({name, value, bool});
                }
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("name", name.value.trim());
                fd.set("filters", JSON.stringify(fs));
                const {filter, created} = (await axios.post(cfg.value.urls.saveCustomFilter, fd)).data;
                const cfs = [...customFilters.value];
                const fidx = cfs.findIndex(f=>f.name==filter.name);
                if(fidx < 0){
                    cfs.push(filter);
                }
                else{
                    cfs[fidx] = filter;
                }
                emit("update:customFilters", cfs);
                Notify.create({
                    message: `Filter set ${created ? 'created' : 'updated'}`,
                    type: "positive",
                })
                dialog.value = false;

            };

            const OKLabel = computed(function(){
                if(name.value && customFilters.value.map(f=>f.name).includes(name.value.trim())){
                    return "Update";
                }
                return "Add";
            });

            return {
                dialog, search, name, OKLabel, save
            }
        }
    }
</script>
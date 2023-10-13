<template>
    <div class="notebook q-my-lg">
        <div>
            <h4 v-if="collection" class="q-my-sm">
                <i class="far fa-copy q-mr-sm"></i>
                {{ collection.name }}
            </h4>
            <h5 class="text-sx-black q-my-md">Project: {{project.name}}</h5>

            <!-- <div class="q-mt-md text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div> -->
            
            <div class="q-my-md q-pa-sm fs-11 bg-sx-light-gray flex items-center grid-gap-05" style="border-top: solid #d2d2d2 1px; border-bottom: solid #d2d2d2 1px;">
                <div class="text-weight-bold">
                    <i class="far fa-users"></i>
                    People
                </div>
                <div class="flex grid-gap-025">
                    <q-chip class="q-ma-none text-sx-white fs-08" size="sm" color="primary" v-for="r in project.roles">
                        <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                        {{ r.user.fullname }}
                    </q-chip>
                </div>
            </div>
        </div>
        
        <div v-if="!collection" class="q-my-sm">
            <div class="sx-top q-mb-xs">
                <div class="sx-title fs-12 fw-500 q-pl-sm">
                    <i class="far fa-copy q-mr-sm"></i>
                    Collections
                </div>
                
                <q-btn @click="addCollection" color="primary" size="sm" class="q-ml-sm q-px-sm">
                    <q-icon name="fas fa-plus-circle q-mr-sm" color="sx-green"></q-icon>
                    <span class="fs-08">Collection</span>
                    <q-tooltip>Add collection</q-tooltip>
                </q-btn>
                
            </div>
            
            <q-list class="q-px-md q-py-sm" style="border: solid var(--sx-dark-gray) 2px">
                <q-item :key="c.pk" v-for="c in collections" tag="a" :href="c.url" class="flex items-center grid-gap-05 fw-500 collection">
                    <i class="far fa-copy"></i>
                    <q-item-section>
                        {{c.name}}
                    </q-item-section>
                    <q-chip color="sx-green" class="q-ma-none text-sx-white fs-08" size="sm">Created: {{ new Date(c.created).toDateString() }}</q-chip>
                </q-item>
            </q-list>
        </div>

        <div class="q-py-sm flex justify-between q-mt-md">
            <div class="sx-title">
                <i class="far fa-list-ul q-mr-sm"></i>
                Records
            </div>
            
            <q-btn v-if="!addRecord" @click="addRecord = !addRecord" color="primary" size="sm" class="q-px-sm fw-500">
                <i class="fas fa-plus-circle fs-15 text-sx-green"></i>
                <span class="q-pl-sm fs-09">Add record</span>
                <q-tooltip>Add record</q-tooltip>
            </q-btn>
            
        </div>

        <q-dialog persistent :model-value="addRecord!==false" full-width @hide="addRecord=false">

            <q-card class="q-mb-lg q-pa-lg bg-sx-light-gray">
                <dialog-header>
                    <div class="q-mb-xs flex items-center fs-15">
                        <q-icon name="fas fa-plus-circle q-mr-sm" color="sx-green"></q-icon>
                        <template v-if="addRecord===true">New record</template>
                        <template v-else>Revise record</template>
                    </div>
                </dialog-header>
                <record-form
                    @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                    @added="recAdded" @revised="recRevised"
                    :form="form" :project="project" :collection="collection"></record-form>
            </q-card>
        </q-dialog>
        
        <q-timeline color="accent" class="q-mt-lg q-px-md">

            <q-timeline-entry
            v-for="e in entries"
            :title="e.latest.title"
            :subtitle="new Date(e.latest.created).toLocaleString()"
            icon="far fa-text"
            >
                <record-component :record="e" @addRecord="addRecord=$event" ></record-component>
            </q-timeline-entry>
        </q-timeline>
    </div>
</template>

<style scoped>

    /*img{
        max-width: 100%;
    }

    .entry-buttons{
        position: absolute;
        top: 0px;
        right: 0px;
    }*/

    .collection + .collection {
        border-top: solid #d2d2d2 1px;
    }

</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch} from "vue";
    import {Dialog, Cookies, Notify} from "quasar";
    // import {QTimeline, QBtn, QEditor, QUploader, date} from "quasar";
    import {hasKey, keySort, urls} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import RecordForm from "./RecordForm"
    import RecordComponent from "./RecordComponent"
    
    // import DateTimeInput from "@screenx/core/components/forms/DateTimeInput";

    export default {
        components: {
            RecordForm, RecordComponent, DialogHeader
        },
        props: ["initRecords", "project", "collection", "collections", "form"],
        setup(props){
            const {initRecords, project, collection} = toRefs(props);

            function addCollection(){
                Dialog.create({
                    title: "Add new collection",
                    prompt: {
                        model: "",
                        type: "text",
                        label: "Collection name",
                        isValid: val=>val.length > 2,
                    },
                    cancel: true,
                }).onOk(async function(name){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("name", name);
                    fd.set("project", project.value.pk);
                    if(collection.value){
                        fd.set("parent", collection.value.pk);
                    }
                    const res = (await axios.post(
                        await urls("notebook:add-collection"),
                        fd
                    )).data;
                    if(res.status){
                        window.location = res.object.url;
                    }
                });
            }

            const entries = ref([...initRecords.value]);

            const addRecord = ref(false);

            function recRevised(rec){
                for(let i=0; i < entries.value.length; i++){
                    const e = entries.value[i];
                    console.log(e);
                    if(e.pk == rec.pk){
                        entries.value[i] = rec;
                        break;
                    }
                }
                addRecord.value = false;
                Notify.create({
                    message: "New revision of record added",
                    type: "positive",
                });
            }

            function recAdded(rec){
                entries.value.unshift(rec);
                addRecord.value = false;
                Notify.create({
                    message: "New record added",
                    type: "positive",
                });
            }
            
            return {
                entries, addRecord, addCollection, recRevised, recAdded
            }
        },
    }
</script>
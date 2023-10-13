<template>
    <div class="sx-container notebook q-my-lg">
        <div>
            <h4 v-if="collection" class="q-my-sm">
                <i class="far fa-copy q-mr-sm"></i>
                {{ collection.name }}
            </h4>
            <h5 class="text-sx-dark-gray q-my-md">Project: {{project.name}}</h5>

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
        
        <div v-if="!collection" class="q-my-sm q-px-md q-py-sm">
            <div class="sx-top">
                <div class="sx-title fs-12">
                    <i class="far fa-copy q-mr-sm"></i>
                    Collections
                    
                    <q-btn @click="addCollection" color="sx-green" size="sm" class="q-ml-sm" icon="fas fa-plus" round>
                        <q-tooltip>Add collection</q-tooltip>
                    </q-btn>
                </div>
                
            </div>
            
            <q-list>
                <q-item :key="c.pk" v-for="c in collections" tag="a" :href="c.url" class="flex items-center grid-gap-05 fw-500 collection">
                    <i class="far fa-copy"></i>
                    <q-item-section>
                        {{c.name}}
                    </q-item-section>
                </q-item>
            </q-list>
        </div>

        <div class="q-py-sm flex justify-between">
            
            <q-btn @click="addRecord = !addRecord" color="accent" icon="far fa-plus" size="md" rounded>
                <span class="q-pl-sm fs-11">Add record</span>
                <q-tooltip>Add record</q-tooltip>
            </q-btn>
            
            <div></div>
        </div>

        <template v-if="addRecord">
            <h4 class="q-mb-xs flex items-center">
                <q-icon name="fas fa-plus-circle q-mr-md" color="sx-green"></q-icon>
                <template v-if="addRecord===true">New record</template>
                <template v-else>Revise record</template>
            </h4>
            <q-card class="q-mb-lg q-pa-lg bg-sx-light-gray">
                <record-form
                    @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                    @added="entries.unshift($event); addRecord=false;"
                    :form="form" :project="project" :collection="collection"></record-form>
            </q-card>
        </template>
        
        <q-timeline color="accent" class="q-mt-xl">

            <q-timeline-entry
            v-for="e in entries"
            :title="e.latest.title"
            :subtitle="new Date(e.latest.created).toLocaleString()"
            icon="far fa-text"
            >
                <record-component :record="e" @addRecord="addRecord=$event"></record-component>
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
        border-top: solid var(--sx-light-black) 1px;
    }

</style>

<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch} from "vue";
    import {Dialog, Cookies} from "quasar";
    // import {QTimeline, QBtn, QEditor, QUploader, date} from "quasar";
    import {hasKey, keySort, urls} from "@screenx/core/utils";
    import RecordForm from "./RecordForm"
    import RecordComponent from "./RecordComponent"
    
    // import DateTimeInput from "@screenx/core/components/forms/DateTimeInput";

    export default {
        components: {
            RecordForm, RecordComponent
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
            
            return {
                entries: ref([...initRecords.value]), addRecord: ref(false), addCollection
            }
        },
    }
</script>
import axios from "axios";
import {nextTick} from "vue";
import {Cookies, Notify, Dialog} from "quasar";
import {urls} from "@screenx/core/utils";


export default function(project, collection, concept, hasConcept, addRecord, addCollectionTree, updateCollectionTree){
    async function checkConcept(rec=null){
        const params = {};
        if(rec){
            params["record"] = rec.id;
        }
        else{
            params.project = project.value.id;
            params.collection = collection.value?.id;
        }
        const res = (await axios.get(await urls("notebook:get-concept"), {params})).data;
        concept.value = res.result;
        addRecord.value = rec || true;
    }

    async function _recSign(rec){
        const fd = new FormData();
        fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
        fd.set("project", project.value.id);
        fd.set("record", rec === true ? -1 : rec.id);
        if(collection.value){
            fd.set("collection", collection.value.id);
        }
        const res = (await axios.post(await urls("notebook:sign"), fd)).data;
        if(res.reload){
            window.location.reload();
        }
        else{
            rec.latest = res.object;
            if(res.signed){
                project.value.signed = res.signed;
            }
        }

    }

    async function recSign(rec){
        if(rec === true){
            const res = (await axios.get(await urls("notebook:sign"), {
                params: {
                    project: project.value.id,
                    collection: collection.value?.id,
                }
            })).data;
            if(res.count > 0){
                Dialog.create({
                    title: "Signiture confirmation",
                    message: `You are about to sign ${res.count} record(s). Do you wish to proceed?`,
                    cancel: true,
                }).onOk(function(){
                    _recSign(rec);
                });
            }
            else{
                Notify.create({
                    message: "Nothing to sign",
                    type: "warning",
                });
            }
        }
        else{
            _recSign(rec);
        }
    }

    function addCollection(){
        Dialog.create({
            title: `Add new collection to ${collection.value ? collection.value.name : project.value.name}`,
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
            fd.set("project", project.value.id);
            if(collection.value){
                fd.set("collection", collection.value.id);
            }
            const res = (await axios.post(
                await urls("notebook:add-collection"),
                fd
            )).data;
            if(res.status){
                addCollectionTree(res.object);

                // setCollection(res.object.id);
                // window.location = res.object.url;
            }
            else if(res.message){
                Notify.create({
                    message: res.message,
                    type: "negative",
                });
            }
        });
    }

    function handleConcept(added, revision, coll=null){
        if(coll){
            updateCollectionTree(coll);
        }
        if(revision){
            revision.has_concept = added;
        }
        else{
            if(collection.value){
                collection.value.has_concept[0] = added;
            }
            else{
                hasConcept.value = added;
            }
        }
    }

    async function getRecords(){
        const args = {project: project.value.id};
        if(collection.value){
            args.collection = collection.value.id;
        }
        const res = await axios.get(await urls("notebook:get-records", [], args));
        return res.data.results;
    }

    return {
        checkConcept, recSign, addCollection, handleConcept, getRecords
    }
}
<template>
    <div>
        <div>
            <q-tabs v-model="tab" align="justify" inline-label active-color="accent">
                <q-tab name="general" label="General" icon="fa fa-sliders-h"></q-tab>
                <q-tab name="ontology" label="Ontology" icon="fa fa-project-diagram"></q-tab>
                <q-tab name="users" label="Users" icon="fa fa-users"></q-tab>
            </q-tabs>
            <q-tab-panels v-model="tab">
                <q-tab-panel name="general">
                    <custom-settings v-if="settings !== null" v-model="settings" :errors="errors" />
                </q-tab-panel>
                <q-tab-panel name="ontology">
                    <ontology-select no-save-button :group="group" v-model="ontologies"></ontology-select>
                </q-tab-panel>
                <q-tab-panel name="users">
                    <browse-component
                        horizontal data-classes="col" :default-order="false" :cfg="usrCfg"
                        :label-col="false" :id-col="false" :cols="userCols"
                    >
                            <template #col-active="{object}">
                                <q-icon
                                    :name="object.is_active ? 'fa fa-check' : 'fa fa-times'"
                                    :color="object.is_active ? 'positive' : 'negative'"
                                />
                            </template>
                    </browse-component>
                </q-tab-panel>
            </q-tab-panels>
        </div>
        <div class="flex justify-end q-pa-sm bg-sx-light-gray">
            <q-btn class="fs-08" icon="fas fa-check-circle" color="sx-dark-green" label="Update" @click="submit"></q-btn>
        </div>
    </div>

</template>

<script>
    import {ref, toRefs, computed} from "vue";
    import axios from "axios";
    import {Cookies, Notify} from "quasar";

    import OntologySelect from "@screenx/core/edit_project/UsergroupOntologySelect";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import {urls, hasKey, browseCfg} from "@screenx/core/utils";
    import BrowseComponent from "../BrowseComponent";
    import CustomSettings from "./CustomSettings";
    import {getFlatValue} from "./CustomSettings";

    export default {
        components: {
            OntologySelect, DialogHeader, CustomSettings, BrowseComponent
        },
        props: {
            group: Object,
        },
        setup(props){
            const {group} = toRefs(props);
            const dialog = ref(false);
            const settings = ref(null);
            const errors = ref({});
            (async function(){
                const res = await axios.get(await urls("usergroup-settings", [group.value.id]));
                settings.value = res.data.settings;

            })();
            const ontologies = ref(null);
            async function updateOnto(){
                if(ontologies.value !== null){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("ontologies", JSON.stringify(ontologies.value));
                    await axios.post(await urls("projects:onto-group-ontologies", [group.value.id]), fd);
                }
            }

            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("value", JSON.stringify(getFlatValue(settings.value)));
                errors.value = {};
                const res = await axios.post(await urls("usergroup-settings", [group.value.id]), fd);
                if(res.data.status){
                    await updateOnto()
                    Notify.create({
                        message: "Groups settings saved",
                        type: "positive",
                    });
                }
                else{
                    errors.value = res.data.errors;
                }
            }

            const tab = ref("general");
            const usrCfg = ref(null);
            browseCfg("users").then(async function(cfg){
                usrCfg.value = cfg;
            })

            const userCols = ref([
                {
                    name: "firstName",
                    label: "First name",
                    value: "first_name"
                },
                {
                    name: "lastName",
                    label: "Last name",
                    value: "last_name"
                },
                {
                    name: "email",
                    label: "E-mail",
                    value: "email"
                },
                {
                    name: "active",
                    label: "Active",
                },

            ]);

            return {
                dialog, settings, submit, errors, tab, ontologies, usrCfg, userCols
            }
        }
    }
</script>
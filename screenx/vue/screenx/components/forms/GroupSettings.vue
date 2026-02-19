<template>
    <div>
        <div>
            <q-tabs v-model="tab" align="justify" inline-label active-color="accent">
                <q-tab v-if="group.head" name="general" label="General" icon="fa fa-sliders-h"></q-tab>
                <q-tab v-if="group.head" name="ontology" label="Ontology" icon="fa fa-project-diagram"></q-tab>
                <q-tab name="users" label="Users" icon="fa fa-users"></q-tab>
                <template v-if="group.head">
                    <q-tab v-for="(gs, name) in groupSettings" :name="name" :label="gs.label" :icon="gs.icon"></q-tab>
                </template>
            </q-tabs>
            <q-tab-panels v-model="tab">
                <q-tab-panel v-if="group.head" name="general">
                    <custom-settings v-if="settings !== null" v-model="settings" :errors="errors" />
                </q-tab-panel>
                <q-tab-panel v-if="group.head" name="ontology">
                    <ontology-select no-save-button :group="group" v-model="ontologies"></ontology-select>
                </q-tab-panel>
                <q-tab-panel name="users">
                    <browse-component
                        data-classes="col" :default-order="false" :cfg="usrCfg" v-if="usrCfg" :select="group.head" :prefilters="[{name: 'user_groups', value: {value: [group.id]}}]"
                        :label-col="false" :id-col="false" :cols="userCols" ref="ubrowse" :horizontal="$q.screen.gt.md"
                    >
                            <template #col-active="{object}">
                                <div v-if="toggleIds.has(object.id)"
                                    class="toggle-mark"
                                    :class="`bg-${object.is_active ? 'negative' : 'positive'}`">
                                </div>

                                <q-icon
                                    :name="object.is_active ? 'fa fa-check' : 'fa fa-times'"
                                    :color="object.is_active ? 'positive' : 'negative'"
                                />
                            </template>
                            <template #preData="{selection}" v-if="group.head">
                                <q-btn label="Toggle active" color="primary" @click="toggle(selection)" />
                            </template>
                            <template #col-contact="{object}">
                                <div>
                                    <a v-if="object.email" :href="`mailto:${object.email}`">
                                        <q-icon name="far fa-envelope" />
                                        {{object.email}}
                                    </a>
                                </div>
                                <div v-for="p in object.phone_numbers">
                                    <a :href="`tel:${p}`">
                                        <q-icon name="far fa-phone" />
                                        {{p}}
                                    </a>
                                </div>
                                <div v-if="object.url">
                                    <a :href="object.url">
                                        <q-icon name="far fa-link" />
                                        {{object.url}}
                                    </a>
                                </div>
                            </template>
                    </browse-component>
                </q-tab-panel>
                <template v-if="group.head">
                    <q-tab-panel v-for="(gs, name) in groupSettings" :name="name">
                        <component :is="gsComponent[name]" :group-id="group.id" />
                    </q-tab-panel>
                </template>
            </q-tab-panels>
        </div>
        <div class="flex justify-end q-pa-sm bg-sx-light-gray" v-if="group.head">
            <q-btn class="fs-08" icon="fas fa-check-circle" color="sx-dark-green" label="Update" @click="submit"></q-btn>
        </div>
    </div>

</template>

<style scoped>
    .toggle-mark{
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        opacity: .22;
    }
</style>

<script>
    import {ref, toRefs, computed, inject, defineAsyncComponent} from "vue";
    import axios from "axios";
    import {Cookies, Notify} from "quasar";

    import OntologySelect from "@screenx/core/edit_project/UsergroupOntologySelect.vue";
    import DialogHeader from "@screenx/core/components/DialogHeader.vue";
    import {urls, hasKey, browseCfg} from "@screenx/core/utils.js";
    import BrowseComponent from "../BrowseComponent.vue";
    import CustomSettings from "./CustomSettings.vue";
    import {getFlatValue} from "./CustomSettings.vue";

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
            if(group.value.head){
                (async function(){
                    const res = await axios.get(await urls("usergroup-settings", [group.value.id]));
                    settings.value = res.data.settings;

                })();
            }
            const ontologies = ref(null);
            async function updateOnto(){
                if(ontologies.value !== null){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("ontologies", JSON.stringify(ontologies.value));
                    await axios.post(await urls("projects:onto-group-ontologies", [group.value.id]), fd);
                }
            }

            const toggleIds = ref(new Set());
            const ubrowse = ref(null);
            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("value", JSON.stringify(getFlatValue(settings.value)));
                errors.value = {};
                const res = await axios.post(await urls("usergroup-settings", [group.value.id]), fd);
                if(res.data.status){
                    await updateOnto()
                    if(toggleIds.value.size){
                        const ufd = new FormData();
                        ufd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                        for(const i of toggleIds.value){
                            ufd.append("id", i);
                        }
                        axios.post(await urls("users:deactivate"), ufd);
                        toggleIds.value.clear();
                        if(ubrowse.value){
                            ubrowse.value.getQueryIds();
                        }
                    }
                    Notify.create({
                        message: "Groups settings saved",
                        type: "positive",
                    });
                }
                else{
                    errors.value = res.data.errors;
                }
            }

            const tab = ref(group.value.head ? "general" : "users");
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
                    name: "contact",
                    label: "Contacts",
                    // value: "email"
                },
                {
                    name: "active",
                    label: "Active",
                },

            ]);
            const user = inject("user");

            function toggle(ids){
                for(const i of ids){
                    if(user.pk == i){
                        Notify.create({
                            message: "Cannot deactivate yourself",
                            type: "warning",
                        });
                        return;
                    }
                    if(toggleIds.value.has(i)){
                        toggleIds.value.delete(i);
                    }
                    else{
                        toggleIds.value.add(i);
                    }
                }
            }

            const groupSettings = inject("groupSettings") || {};
            const gsComponent = {};
            for(const name of Object.keys(groupSettings)){
                const {app, component} = groupSettings[name];
                gsComponent[name] = defineAsyncComponent(
                    async function(){
                        const a = await import(`@screenx/${app}/config/apps`);
                        return a.default[name];
                    }
                )
            }

            return {
                dialog, settings, submit, errors, tab, ontologies, usrCfg, userCols, toggle, toggleIds, ubrowse,
                groupSettings, gsComponent
            }
        }
    }
</script>
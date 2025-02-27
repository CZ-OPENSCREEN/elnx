<template>
    <div>
        <q-btn label="Ontology select" color="primary" @click="dialog=true" class="q-ma-md" />
        <!-- <q-list v-if="settings !== null">
            <template v-for="{label, items} in settings" :key="label">
                <q-item-label class="bg-primary text-white" header>{{label}}</q-item-label>
                <template v-for="i in items" :key="i.name">
                    <q-item>
                        <q-item-section>
                            <q-input v-bind="i.props" :label="i.label" v-model="i.value"></q-input>
                        </q-item-section>
                    </q-item>
                </template>
            </template>
            <q-item v-for="s in settings" :key="s.name">
            </q-item>
        </q-list> -->
        <custom-settings ref="cs" v-if="settings !== null" v-model="settings" :errors="errors"></custom-settings>

        <q-dialog full-width full-height v-model="dialog">
            <q-card>
                <dialog-header>Select group ontologies</dialog-header>
                <q-card-section>
                    <ontology-select :group="group"></ontology-select>
                </q-card-section>
            </q-card>
        </q-dialog>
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
    import {urls, hasKey} from "@screenx/core/utils";
    import CustomSettings from "./CustomSettings";

    export default {
        components: {
            OntologySelect, DialogHeader, CustomSettings,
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
            const cs = ref(null);

            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("value", JSON.stringify(cs.value.flatValue));
                errors.value = {};
                const res = await axios.post(await urls("usergroup-settings", [group.value.id]), fd);
                if(res.data.status){
                    Notify.create({
                        message: "Groups settings saved",
                        type: "positive",
                    });
                }
                else{
                    errors.value = res.data.errors;
                }
            }

            return {
                dialog, settings, submit, errors,cs
            }
        }
    }
</script>
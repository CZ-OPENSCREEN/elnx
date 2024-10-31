<template>
    <div>
        <q-btn label="Add new metadata template" icon="fa fa-plus-circle" color="accent" @click="dialog=true"></q-btn>
        <q-list>
            <template v-if="templates.length">
                <q-item v-for="{pk, name} in templates">
                    <q-item-section>{{name}}</q-item-section>
                </q-item>
            </template>
            <q-item v-else>
                <q-item-section avatar>
                    <q-icon name="fa fa-info-circle" color="info"></q-icon>
                </q-item-section>
                <q-item-section>
                    No templates yet
                </q-item-section>
            </q-item>
        </q-list>
        <q-dialog v-model="dialog" full-width full-height>
            <q-card>
                <dialog-header>Metadata template</dialog-header>
                <q-card-section>
                    <q-input label="Name" v-model="name"></q-input>
                    <div class="flex q-gutter-lg">
                        <q-toggle name="public" label="Public" v-model="pub"></q-toggle>
                        <q-select
                            option-label="name" option-value="pk" label="User groups" multiple use-chips
                            :options="userGroups" v-model="selectedGroups" class="groups"
                        ></q-select>
                    </div>
                    <metadata-description ref="mdRef" template edit></metadata-description>
                </q-card-section>
                <q-card-actions align="right">
                    <q-btn label="Save" color="accent" @click="submit"></q-btn>
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<style scoped>
    .groups{
        min-width: 300px;
    }
</style>

<script>
    import axios from "axios";
    import {ref, inject} from "vue";
    import {Cookies} from "quasar";
    
    import {urls} from "@screenx/core/utils";
    import DialogHeader from "@screenx/core/components/DialogHeader";

    import MetadataDescription from "./MetadataDescription";
    export default {
        components: {DialogHeader, MetadataDescription},
        setup(props){
            const templates = ref([]);
            async function getTemplates(){
                templates.value = (await axios.get(await urls("notebook:metadata-template"))).data.results;
            }
            const user = inject("user");
            const userGroups = user.groups;
            getTemplates();
            const dialog = ref(false);
            const mdRef = ref(null);
            const name = ref("");
            const pub = ref(false);
            const selectedGroups = ref([]);

            async function submit(){
                if(mdRef.value.validate()){
                    const data = {
                        data: mdRef.value.save(),
                        name: name.value,
                        public: pub.value,
                        usergroups: selectedGroups.value.map(u=>u.pk),
                    };
                    await axios.post(
                        await urls("notebook:metadata-template"), data, {
                            headers: {
                                "X-CSRFToken": Cookies.get("csrftoken"),
                            }
                        }
                    );
                    dialog.value = false;
                    getTemplates();
                }
            }


            return {
                templates, dialog, mdRef, name, submit, pub, userGroups, selectedGroups
            }
        }
    }
</script>
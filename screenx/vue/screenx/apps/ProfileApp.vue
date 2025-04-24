<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <q-tabs v-model="tab" inline-label align="left" indicator-color="transparent" active-color="accent">
                    <q-tab name="profile" icon="far fa-user" label="Edit user profile" />
                    <q-tab v-for="g in groups" :key="g.id" :name="`group-${g.id}`" icon="far fa-users" :label="`Edit group ${g.name}`" />
                        
                </q-tabs>
                <!-- <div class="sx-title fs-12 q-pb-xs">
                    <i class="far fa-user q-mr-sm"></i>
                    Edit user profile
                </div> -->
                <q-tab-panels v-model="tab" keep-alive>
                    <q-tab-panel name="profile">
                        <q-card>
                            <profile-form v-bind="$attrs" :extra-data="extraData">
                                <div>
                                    <q-list dense bordered>
                                        <q-expansion-item
                                            expand-separator
                                            label="Notifications"
                                            icon="fa fa-comment-alt-lines"
                                        >
                                            <template v-for="{label, items} in notifications">
                                                <q-item-label class="bg-primary text-white" header>{{label}}</q-item-label>
                                                <q-item v-for="{label: nlabel, value} in items">
                                                    <q-item-section>
                                                        <div class="notification-label">{{nlabel}}</div>
                                                    </q-item-section>
                                                    <q-item-section side>
                                                        <div>
                                                            
                                                            <q-toggle v-for="(v, k) in value" :label="notifLabels[k]" v-model="value[k]"></q-toggle>
                                                        </div>
                                                    </q-item-section>
                                                </q-item>
                                                
                                            </template>
                                                    <!-- <div>
                                                        <q-toggle v-for="(v, k) in value" v-model="v" label=></q-toggle>
                                                    </div> -->
                                            <!-- <q-item-section class="q-pa-sm">
                                                <div v-for="{label, items} in notifications" class="flex justify-between items-center">
                                                </div>
                                            </q-item-section> -->
                                        </q-expansion-item>
                                    </q-list>
                                </div>
                                <div>
                                    <q-list dense bordered>
                                        <q-expansion-item
                                            expand-separator
                                            label="User settings"
                                            icon="fa fa-sliders-h"
                                        >
                                            <custom-settings dense ref="settingsRef" v-model="userSettings"></custom-settings>
                                        </q-expansion-item>
                                    </q-list>
                                </div>
                            </profile-form>
                        </q-card>
                        <slot></slot>
                    </q-tab-panel>
                    <q-tab-panel v-for="g in groups" :key="g.id" :name="`group-${g.id}`">
                        <q-card>
                            <group-settings :group="g"></group-settings>
                        </q-card>
                    </q-tab-panel>
                </q-tab-panels>
            </div>
<register></register>
        </template>

    </screenx-template>
</template>

<style scoped>
    .center{
        width: 800px;
    }

    .notification-label{
        font-size: 1.2em;
/*        font-weight: bold;*/
    }
</style>

<script>
    import {ref, computed, toRefs, inject} from "vue";

    import initData from "@screenx/core/initData";
    import {urls, hasKey} from "@screenx/core/utils";

    import ProfileForm from "../components/forms/ProfileForm";
    import GroupSettings from "../components/forms/GroupSettings";
    import CustomSettings from "../components/forms/CustomSettings";
    import Register from "../components/forms/Register.vue";
    export default {
        components: {
          Register, ProfileForm, GroupSettings, CustomSettings
        },
        props: ["deviceBooking", "notifications", "settings"],
        setup(props){

            const {notifications: notif, settings} = toRefs(props);
            const tab = ref("profile");

            const notifLabels = {
                email: "E-mail",
                slack: "Slack",
            }
            const notifications = ref({...notif.value});
            // const notifications = ref([
            //     {name: "Project created", key: "Project.created", notifications: {email: true}},
            //     {name: "Project role changed", key: "Project.role", notifications: {email: true}},
            //     {name: "Project status changed", key: "Project.status", notifications: {email: true}},
            // ]);

            // for(const n of notifications.value){
            //     for(const k of Object.keys(n.notifications)){
            //         if(hasKey(notif.value, n.key) && hasKey(notif.value[n.key], k)){
            //             n.notifications[k] = notif.value[n.key][k];
            //         }
            //     }
            // }
            
            const settingsRef = ref(null);

            const extraData = computed(function(){
                const res = [];
                for(const n of Object.values(notifications.value)){
                    for(const {name, value} of n.items){
                        res.push({name, value})
                    }
                }
                return {notifications: res, settings: settingsRef.value?.getFlatValue(userSettings.value)};
            });

            const user = inject("user");
            const groups = computed(function(){
                const res = [];
                for(const g of user.groups){
                    if(g.head){
                        res.push(g);
                    }
                }
                return res;
            });

            const userSettings = ref({...settings.value});

            // const userSettings = ref({
            //     test: {
            //         label: "Test",
            //         items: [
            //             {name: "test", label: "Nasrat", type: "str", value: ""},
            //             {name: "test 2 ", label: "A rozmazat", type: "str", value: ""},
            //         ]
            //     }
            // });


            return{
                notifications, notifLabels, extraData, tab, groups, userSettings,
                settingsRef
            }
        }
    }
</script>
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
                                
                                <q-list bordered>
                                    <q-expansion-item
                                        expand-separator
                                        label="Notifications"
                                        icon="fa fa-comment-alt-lines"
                                    >
                                        <q-item-section class="q-pa-sm">
                                            <div v-for="n in notifications" class="flex justify-between items-center">
                                                <div class="notification-label">{{n.name}}</div>
                                                <div>
                                                    <q-toggle v-for="(v, k) in n.notifications" label="E-mail" v-model="n.notifications[k]"></q-toggle>
                                                </div>
                                            </div>
                                        </q-item-section>
                                    </q-expansion-item>
                                </q-list>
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
    export default {
        components: {
            ProfileForm, GroupSettings
        },
        props: ["deviceBooking", "notifications"],
        setup(props){

            const {notifications: notif} = toRefs(props);
            const tab = ref("profile");

            const notifLabels = {
                email: "E-mail"
            }

            const notifications = ref([
                {name: "Project created", key: "Project.created", notifications: {email: true}},
                {name: "Project role changed", key: "Project.role", notifications: {email: true}},
                {name: "Project status changed", key: "Project.status", notifications: {email: true}},
            ]);

            for(const n of notifications.value){
                for(const k of Object.keys(n.notifications)){
                    if(hasKey(notif.value, n.key) && hasKey(notif.value[n.key], k)){
                        n.notifications[k] = notif.value[n.key][k];
                    }
                }
            }

            const extraData = computed(function(){
                const res = [];
                for(const n of notifications.value){
                    res.push({key: n.key, notifications: n.notifications})
                }
                return {notifications: res};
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

            return{
                notifications, notifLabels, extraData, tab, groups
            }
        }
    }
</script>
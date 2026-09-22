<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <q-tabs v-model="tab" inline-label align="justify"
                    class="sx-tabs q-px-xs br-3 profile-tabs"
                    indicator-color="transparent"
                    active-bg-color="primary"
                    content-class="bg-sx-light-gray"
                >
                    <q-tab name="profile" icon="far fa-user" label="User profile" />
                    <q-tab v-for="g in user.groups" :key="g.id" :name="`group-${g.id}`" icon="far fa-users" :label="g.name" />
                    <template v-for="ht in hooks.tab" :key="`hook-${ht.name}`">
                        <q-tab :name="`hook-${ht.name}`"
                            v-if="!ht.hide_if_empty || ((hookInit[ht.component] || []).length)"
                            :icon="ht.icon || null" :label="ht.label"
                        >
                            <q-spinner v-if="hookLoading[ht.component]"
                                color="primary" size="1rem" class="q-ml-sm"
                            />
                        </q-tab>
                    </template>
                </q-tabs>
                <!-- <div class="sx-title fs-12 q-pb-xs">
                    <i class="far fa-user q-mr-sm"></i>
                    Edit user profile
                </div> -->
                <q-tab-panels v-model="tab" keep-alive>
                    <q-tab-panel name="profile" class="q-px-xs">
                        <q-card>
                            <profile-form v-bind="$attrs" :extra-data="extraData">
                                <div class="grid-col-span-2">
                                    <q-list dense bordered>
                                        <q-expansion-item
                                            expand-separator
                                            label="Notifications"
                                            icon="fa fa-comment-alt-lines"
                                        >
                                            <div v-for="{label, items} in notifications">
                                                <q-item-label class="bg-primary text-white fw-600" header>{{label}}</q-item-label>
                                                <q-item v-for="{label: nlabel, value} in items">
                                                    <q-item-section>
                                                        <div class="fs-08 fw-500">{{nlabel}}</div>
                                                    </q-item-section>
                                                    <q-item-section side>
                                                        <div>

                                                            <q-toggle v-for="(v, k) in value" :label="notifLabels[k]" v-model="value[k]"></q-toggle>
                                                        </div>
                                                    </q-item-section>
                                                </q-item>
                                            </div>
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
                                <div class="grid-col-span-2" v-if="Object.keys(userSettings).length">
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

                        <template :key="h.name" v-for="h in hooks.main">
                            <template v-if="h.noWrapper">
                                <component :is="hookComponents[h.component]" />
                            </template>
                            <template v-else>
                                <div class="sx-title fs-12 q-pb-xs q-mt-lg">
                                    <q-icon :name="h.icon" v-if="h.icon" class="q-mr-sm" />
                                    {{h.label}}
                                </div>
                                <q-card>
                                    <q-card-section>
                                        <component :is="hookComponents[h.component]" />
                                    </q-card-section>
                                </q-card>
                            </template>
                        </template>
                        <slot></slot>
                    </q-tab-panel>
                    <q-tab-panel v-for="g in user.groups" :key="g.id" :name="`group-${g.id}`" class="q-px-xs">
                        <q-card>
                            <group-settings :group="g"></group-settings>
                        </q-card>
                    </q-tab-panel>
                    <q-tab-panel :name="`hook-${h.name}`" :key="`hook-${h.name}`" v-for="h in hooks.tab" class="q-px-xs">
                        <div v-if="hookLoading[h.component]" class="flex justify-center items-center q-py-xl">
                            <q-spinner color="primary" size="2.5rem" />
                        </div>
                        <component v-else :is="hookComponents[h.component]" :data="hookInit[h.component]" />
                    </q-tab-panel>
                </q-tab-panels>
            </div>
        </template>

    </screenx-template>
</template>

<style>
    .q-tab-panels {
        background-color: unset;
    }

    .q-tabs {
        background-color: unset;
    }

    .profile-tabs .q-tab {
        box-shadow: 0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.24);
        margin: 2px 0px;
    }
</style>

<style scoped>
    .center{
        width: 800px;
    }
</style>

<script>
    import {ref, computed, toRefs, inject, defineAsyncComponent, reactive} from "vue";

    import initData from "../initData.js";
    import {urls, hasKey} from "../utils.js";

    import ProfileForm from "../components/forms/ProfileForm.vue";
    import GroupSettings from "../components/forms/GroupSettings.vue";
    import CustomSettings from "../components/forms/CustomSettings.vue";
    export default {
        components: {
          ProfileForm, GroupSettings, CustomSettings
        },
        props: ["deviceBooking", "notifications", "settings", "hooks"],
        setup(props){

            const {notifications: notif, settings, hooks} = toRefs(props);
            const tab = ref("profile");

            const notifLabels = {
                email: "E-mail",
                slack: "Slack",
            }
            const notifications = ref({...notif.value});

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
            // const groups = computed(function(){
            //     const res = [];
            //     for(const g of user.groups){
            //         if(g.head){
            //             res.push(g);
            //         }
            //     }
            //     return res;
            // });

            const userSettings = ref({...settings.value});

            const hookComponents = {};
            // const hookComponents = {main: [], tabs: []};
            const hookInit = reactive({});
            // hookLoading: init data not loaded yet — the tab (once visible)
            // shows a spinner and its panel shows a loading placeholder.
            const hookLoading = reactive({});
            for(const ht of Object.values(hooks.value)){
                for(const h of ht){
                    const ip = import(`@screenx/${h.module}/hooks/${h.component}`);
                    if(h.init_data){
                        hookInit[h.component] = [];
                        hookLoading[h.component] = true;
                        (async function(promise, hook){
                            try{
                                const r = await promise;
                                // The module may export a getMeta() pre-check
                                // resolving tab visibility from a cheap payload
                                // (with .length) long before the heavy getData()
                                // finishes — the tab shows up early (with a
                                // spinner) without ever flickering for hooks
                                // that end up hidden.
                                if(hook.hide_if_empty && r.getMeta){
                                    const meta = await r.getMeta();
                                    if(!meta || !meta.length) return;
                                    hookInit[hook.component] = meta;
                                }
                                if(r.getData){
                                    hookInit[hook.component] = await r.getData();
                                }
                            } finally {
                                hookLoading[hook.component] = false;
                            }
                        })(ip, h)
                    }
                    hookComponents[h.component] = defineAsyncComponent(
                        ()=>ip
                    )
                }
            }

            return{
                notifications, notifLabels, extraData, tab, /*groups,*/ userSettings,
                settingsRef, user, hookComponents, hookInit,
                hookLoading
            }
        }
    }
</script>

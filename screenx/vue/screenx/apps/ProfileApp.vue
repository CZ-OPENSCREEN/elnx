<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <div class="sx-title fs-12 q-pb-xs">
                    <i class="far fa-user q-mr-sm"></i>
                    Edit user profile
                </div>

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
                <!-- <div class="q-mt-lg" v-if="deviceBooking">
                    <div class="sx-title fs-12 q-pb-xs">
                        <i class="far fa-computer-classic q-mr-sm"></i>
                        My device bookings
                    </div>
                    <q-card>
                        <device-booking-list v-if="dbInit" :form="dbInit.bookingForm" flat></device-booking-list>
                    </q-card>
                </div> -->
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
    import {ref, computed, toRefs} from "vue";

    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import ProfileForm from "@screenx/core/components/forms/ProfileForm";
    // import DeviceBookingList from "@screenx/sxassay/booking/UserList";
    import initData from "@screenx/core/initData";
    import {urls, hasKey} from "@screenx/core/utils";
    export default {
        components: {
            // ScreenxTemplate,
            ProfileForm,
            // DeviceBookingList
        },
        props: ["deviceBooking", "notifications"],
        setup(props){
            // const dbInit = ref(null);

            // urls("device-calendar").then(async url=>{
            //     dbInit.value = await initData(url);
            // });

            const {notifications: notif} = toRefs(props);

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

            return{
                notifications, notifLabels, extraData
            }
        }
    }
</script>
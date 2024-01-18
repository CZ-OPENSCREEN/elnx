<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <div class="sx-title fs-12 q-pb-xs">
                    <i class="far fa-user q-mr-sm"></i>
                    Edit user profile
                </div>

                <q-card>
                    <profile-form v-bind="$attrs"></profile-form>
                </q-card>
                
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

<style>
    .center{
        width: 800px;
    }
</style>

<script>
    import {ref} from "vue";

    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import ProfileForm from "@screenx/core/components/forms/ProfileForm";
    // import DeviceBookingList from "@screenx/sxassay/booking/UserList";
    import initData from "@screenx/core/initData";
    import {urls} from "@screenx/core/utils";
    export default {
        components: {
            // ScreenxTemplate,
            ProfileForm,
            // DeviceBookingList
        },
        props: ["deviceBooking"],
        setup(){
            // const dbInit = ref(null);

            // urls("device-calendar").then(async url=>{
            //     dbInit.value = await initData(url);
            // });
            return{
                // dbInit
            }
        }
    }
</script>
<template>
  <q-layout view="hHh Lpr lFf" :container="embedded">
    <q-header v-if="$slots.header">
        <slot name="header"></slot>
    </q-header>
    <q-header elevated :class="{'bg-dark': !instanceLabel, 'dev': instanceLabel.toUpperCase() == 'DEV'}" v-else-if="!embedded">
      <q-toolbar id="menu" class="justify-between">
        <div class="flex text-weight-bold full-width">
            <q-btn flat type="a" href="/" id="home-button" :class="{'active': nav=='home'}">
                <img height="40" src="./assets/img/screenx-logo-light-2.svg" id="screenx-logo"/>
                <div v-if="nav=='home'" class="absolute-bottom active-indicator"></div>
            </q-btn>

            <nav-menu :navs="navs" :desktop-mode="$q.screen.gt.md" />
        </div>

        <div class="flex no-wrap items-center gap-05">
            <span v-if="instanceLabel" class="text-white instance-label q-pa-none">{{instanceLabel}}</span>
            <q-btn
                dense flat icon="sym_o_calendar_month" v-if="navBooking && $q.screen.gt.md" type="a" :href="navBooking.href"
                :class="{'nav-menu-active': navBooking.active}"
            >
                <q-tooltip>Booking</q-tooltip>
            </q-btn>
            <q-btn
                dense flat icon="sym_o_book_2" v-if="navNotebook && $q.screen.gt.md" type="a" :href="navNotebook.href"
                :class="{'nav-menu-active': navNotebook.active}"
            >
                <q-tooltip>Notebook</q-tooltip>
            </q-btn>
            <q-btn
                dense flat icon="sym_o_upload" v-if="navImport && $q.screen.gt.md" type="a" :href="navImport.href"
                :class="{'nav-menu-active': navImport.active}"
            >
                <q-tooltip>Import</q-tooltip>
            </q-btn>
             <q-btn
                v-if="supportUrl"
                flat icon="sym_o_support_agent" type="a" :href="supportUrl" :target="supportUrl.startsWith('/') ? '' :  '_blank'"
            >
                <q-tooltip>Go to service desk</q-tooltip>
            </q-btn>


            <q-btn flat icon="sym_o_account_circle" class="icon-fill" dense
                   aria-label="Account info" data-testid="account-info" :data-username="user?.username">
                <q-popup-proxy>
                    <!-- v-model:model-value="loginOpened"
                    :persistent="loginPersistent" -->
                    <q-list v-if="user" class="bg-white">
                        <q-item-label header class="text-no-wrap" title="Your username">
                            {{userName}}
                        </q-item-label>
                        <q-item @click="screenxLogout()" clickable>
                            <q-item-section avatar>
                                <q-icon name="sym_o_logout"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                Sign out
                            </q-item-section>
                        </q-item>
                        <q-item  tag="a" :href="profileUrl" clickable>
                            <q-item-section avatar>
                                <q-icon name="sym_o_manage_accounts"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                Profile
                            </q-item-section>
                        </q-item>
                    </q-list>
                    <q-btn type="a" href="login" icon="sym_o_login" color="primary" label="Login" v-else></q-btn>
                    <!-- <q-card v-else>
                        <q-card-section>
                            <login-form
                                style="min-width: 350px;" class="login-form" @persistence="loginPersistent=$event"
                            />
                        </q-card-section>
                    </q-card> -->
                </q-popup-proxy>
            </q-btn>
        </div>

      </q-toolbar>
    </q-header>


    <resizable-drawer v-model="ldOpen"
                      side="left"
                      :start-width="ldStartWidth"
                      :overlay="letfDrawerOverlay"
                      :fab="!!$slots.left" >
        <slot name="left" />
    </resizable-drawer>

    <resizable-drawer v-if="$slots.right"
                      v-model="rdOpen"
                      side="right"
                      :start-width="rdStartWidth"
                      :overlay="rightDrawerOverlay" >
        <slot name="right" />
    </resizable-drawer>


    <q-page-container style="padding-top: 48px">

        <q-page class='relative-position' :class="pageClasses">
            <slot name="page" :navs="navs">
            </slot>
        </q-page>

        <fab-manager />

    </q-page-container>
  </q-layout>
</template>

<style scoped>
    .login-form{
        pointer-events: all;
    }

    header.dev{
        background-color: #0d47a1;
    }

    .dev #home-button.active{
        background-color: #1976d2 !important;
    }

    #home-button.active{
        background-color: var(--q-dark);
    }

    .nav-menu-active{
        color: var(--q-accent);
    }

    .instance-label{
        font-size: 30px;
        font-weight: bold;
    }

</style>

<script>
import axios from 'axios';
import {ref, inject, computed, provide} from "vue";
import {Screen} from "quasar";

import {urls} from "./utils.js";

import './assets/css/screenx.css';

import logoutNotify from "./composables/logoutNotify.js";
import {useNavigation} from "./composables/navigation.js";
import {useWindowMessages} from "./composables/windowMessages.js";
import {screenxLogout} from "./composables/logout.js";
import FabManager from "./components/FabManager.vue";
import ResizableDrawer from "./components/ResizableDrawer.vue";
import NavMenu from "./components/NavMenu.vue";

export default {
    name: 'LayoutDefault',
    props: {
        pageClasses: {
            type: Array,
            default(){
                return [];
            }
        },
        ldStartWidth: {
            type: Number,
            default: 350,
        },
        rdStartWidth: {
            type: Number,
            default: 350,
        },
        embedded: {
            type: Boolean,
            default: false,
        },
        // navigation: Array,
        // user: Object,
        letfDrawerOverlay: {
            default(){
                return Screen.lt.lg;
            }
        },
        rightDrawerOverlay: {
            default(){
                return Screen.lt.lg;
            }
        },
    },
    components: {
        FabManager, ResizableDrawer, NavMenu,
    },
    setup(props, {slots}){
        const profileUrl = ref("");
        // const {navigation, user} = toRefs(props);
        urls("profile").then(url=>{
            profileUrl.value = url;
        })

        async function getExpiration(){
            return (await axios.get(
                await urls("session-expiration"),
                {
                    params: {
                        session_expiry_check: 1,
                    }
                }
            )).data.expiration;
        }
        logoutNotify(getExpiration);

        const navigation = inject("navigation");
        const {nav, navs} = useNavigation(navigation)

        const navImport = computed(()=>{
            for(const n of navigation){
                if(n.name == "import"){
                    return n;
                }
            }
            return null;
        });

        const navBooking = computed(()=>{
            for(const n of navigation){
                if(n.name.endsWith("-calendar")){
                    return n;
                }
            }
            return null;
        });

        const navNotebook = computed(()=>{
            for(const n of navigation){
                if(n.name == "notebooks_browse"){
                    return n;
                }
            }
            return null;
        });

        const ldOpen = ref(Boolean(slots.left && Screen.gt.sm));
        const rdOpen = ref(true);

        useWindowMessages();

        provide("leftDrawerOpen", ldOpen);
        provide("rigthDrawerOpen", rdOpen);

        return {
            profileUrl, nav, navs, user: inject("user"), navImport, navBooking, navNotebook, supportUrl: inject("support_url"),
            ldOpen, rdOpen, screenxLogout,
        };
    },
    data(){
        // let nav = "home";

        //const loginOpened = window.location.search.startsWith("?next=") || (window.USER == null && window.location.pathname == "/");

        return {
            //loginOpened,
            instanceLabel: window.INSTANCE_LABEL,
            loginPersistent: false,
        }
    },
    computed: {
        userName(){
            const names = [];
            if(this.user.first_name){
                names.push(this.user.first_name);
            }
            if(this.user.last_name){
                names.push(this.user.last_name);
            }
            if(names.length){
                return `${names.join(" ")} [${this.user.username}]`;
            }
            else{
                return this.user.username;
            }
        },
    },
}
</script>

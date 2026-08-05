<template>
  <q-layout view="hHh Lpr lFf" :container="embedded">
    <q-header v-if="$slots.header">
        <slot name="header"></slot>
    </q-header>
    <q-header elevated :class="{'bg-dark': !instanceLabel, 'dev': instanceLabel.toUpperCase() == 'DEV'}" v-else-if="!embedded">
      <q-toolbar id="menu" class="justify-between">
        <div v-if="$q.screen.gt.md" class="flex text-weight-bold">
            <q-btn flat type="a" href="/" id="home-button" :class="{'active': nav=='home'}">
                <img height="40" src="./assets/img/screenx-logo-light-2.svg" id="screenx-logo"/>
                <!-- <div v-if="nav=='home'" class="absolute-bottom active-indicator"></div> -->
            </q-btn>
            
            <q-btn-group flat class="nav-buttons">
                <template
                    :key="n.name" v-for="n in navs"
                >
                    <q-btn-dropdown
                        v-if="!n.omit && n.children.length && n.childrenSplit"
                        class="nav-button"
                        split
                        :class="{'active': nav==n.name}"
                        flat type="a" :href="n.href"
                        :style="n.style"
                        style="font-size: 0.8rem;"
                    >
                        <template #label>
                            <q-icon class="q-mr-sm" :name="n.icon"></q-icon>
                            <span class="nav-label">
                                {{n.icon_only ? '' : n.label}}
                            </span>
                        </template>
                        <template #default>
                            <q-list>
                                <q-item tag="a" :href="ch.href" v-for="ch in n.children" :key="ch.href" class="bg-dark text-white">
                                    <q-item-section avatar>
                                        <q-icon :style="ch.style" :name="ch.icon"></q-icon>
                                    </q-item-section>
                                    <q-item-section>
                                        {{ch.label}}
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </template>
                    </q-btn-dropdown>
                    
                    <q-btn
                        v-else-if="!n.omit"
                        class="nav-button q-px-md"
                        :class="{'active': nav==n.name}"
                        flat type="a" :href="n.href"
                        :style="n.style"
                        style="font-size: 0.8rem;"
                        v-bind="n.events"
                        @mouseenter="closeMenu(n)"
                    >
                        <q-icon class="q-mr-sm" :name="n.icon"></q-icon>
                        <span class="nav-label">
                            {{n.icon_only ? '' : n.label}}
                        </span>
                        <q-icon
                            class="submenu"
                            :class="{'submenu-opened': n.menu}"
                            v-if="n.children.length"
                            name="fa fa-caret-down"
                            right
                        ></q-icon>
                        <q-menu
                            no-parent-event v-model="n.menu" v-if="n.children" v-bind="n.events"
                            :class="{'active': nav==n.name}" :transition-duration="200"
                        >
                            <q-list>
                                <q-item tag="a" :href="ch.href" v-for="ch in n.children" :key="ch.href" class="bg-dark text-white">
                                    <q-item-section avatar>
                                        <q-icon :style="ch.style" :name="ch.icon"></q-icon>
                                    </q-item-section>
                                    <q-item-section>
                                        {{ch.label}}
                                    </q-item-section>
                                </q-item>
                            </q-list>
                        </q-menu>
                        <!-- <div v-if="nav==n.name" class="absolute-bottom active-indicator"></div> -->
                    </q-btn>
                </template>
            </q-btn-group>
        </div>
        
        <div class="flex justify-between full-width" v-else>
            <q-btn flat type="a" href="/">
                <img height="40" src="./assets/img/screenx-logo-light-2.svg" id="screenx-logo" />
                <div v-if="nav=='home'" class="absolute-bottom active-indicator"></div>
            </q-btn>
            <q-btn flat icon="fa fa-bars">
                <q-menu class="full-width bg-dark" self="top middle" style="color: white; border-radius: 0px;">
                    <q-list class="menu_collapsed">
                        <q-item
                            :key="n.name" v-for="n in flatNav"
                            clickable tag="a" :href="n.href"
                            style="border-bottom: solid #d2d2d2 1px;"
                            class="text-uppercase fs-08 fw-500"
                            :active="nav==n.name"
                            active-class="nav-menu-active"
                            :style="n.style"
                        >
                            <q-item-section avatar>
                                <q-icon :name="n.icon"></q-icon>
                            </q-item-section>
                            <q-item-section>{{n.label}}</q-item-section>
                        </q-item>
                    </q-list>
                </q-menu>
            </q-btn>
        </div>

        <div class="flex no-wrap items-center">
            <span v-if="instanceLabel" class="text-white instance-label q-pa-none">{{instanceLabel}}</span>
            <q-btn
                flat icon="far fa-calendar-alt" v-if="navBooking && $q.screen.gt.md" type="a" :href="navBooking.href"
                :class="{'nav-menu-active': navBooking.active}"
            >   
                <q-tooltip>Booking</q-tooltip>
            </q-btn>
            <q-btn
                flat icon="far fa-book" v-if="navNotebook && $q.screen.gt.md" type="a" :href="navNotebook.href"
                :class="{'nav-menu-active': navNotebook.active}"
            >   
                <q-tooltip>Notebook</q-tooltip>
            </q-btn>
            <q-btn
                flat icon="far fa-download fa-rotate-180" v-if="navImport && $q.screen.gt.md" type="a" :href="navImport.href"
                :class="{'nav-menu-active': navImport.active}"
            >   
                <q-tooltip>Import</q-tooltip>
            </q-btn>
            <!-- <q-btn
                flat icon="far fa-headset" type="a" href="***REMOVED***" target="_blank"
             -->   
             <q-btn
                v-if="supportUrl"
                flat icon="far fa-headset" type="a" :href="supportUrl" :target="supportUrl.startsWith('/') ? '' :  '_blank'"
            >   
                <q-tooltip>Go to service desk</q-tooltip>
            </q-btn>


            <q-btn flat :icon="`${user ? 'fad' : 'far'} fa-user`" style="--fa-secondary-color: var(--q-accent); --fa-secondary-opacity: 1"
                   aria-label="Account info" data-testid="account-info">
                <q-popup-proxy>
                    <!-- v-model:model-value="loginOpened"
                    :persistent="loginPersistent" -->
                    <q-list v-if="user" class="bg-white">
                        <q-item-label header class="text-no-wrap" title="Your username">
                            {{userName}}
                        </q-item-label>
                        <q-item @click="logout()" clickable>
                            <q-item-section avatar>
                                <q-icon name="fa fa-sign-out"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                Sign out
                            </q-item-section>
                        </q-item>
                        <q-item  tag="a" :href="profileUrl" clickable>
                            <q-item-section avatar>
                                <q-icon name="fa fa-user-cog"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                Profile
                            </q-item-section>
                        </q-item>
                    </q-list>
                    <q-btn type="a" href="login" icon="fa fa-sign-in" color="primary" label="Login" v-else></q-btn>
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


    <q-drawer
      v-model="ldOpen"
      bordered
      class="bg-grey-2 relative-position"
      :width="ldWidth"
      :overlay="letfDrawerOverlay"
      behavior="desktop"
      style="padding-bottom: 5rem;"
      side="left"
    >
        <div id="leftDrawerResize"
            v-touch-pan.horizontal.prevent.mouse="resizeLd"
        ></div>
        <slot name="left">
        </slot>
    </q-drawer>

    <q-drawer
      v-if="$slots.right"
      v-model="rdOpen"
      bordered
      class="bg-grey-2 relative-position"
      :width="rdWidth"
      :overlay="rightDrawerOverlay"
      behavior="desktop"
      style="padding-bottom: 5rem;"
      side="right"
    >
        <div id="rightDrawerResize"
            v-touch-pan.horizontal.prevent.mouse="resizeRd"
        ></div>
        <slot name="right">
        </slot>
    </q-drawer>
    

    <q-page-container style="padding-top: 48px">
        <!--div v-if="!user && loginOpened" class="flex justify-center q-my-xl q-mx-md">
            <div style="width: clamp(350px, 100%, 450px)">
                <div class="fw-600 fs-15 flex items-center grid-gap-025">
                    <img height="24" :src="screenxIcon" />
                    Login
                </div>
                <q-card class="sx-form q-pa-md" style="min-width: 350px;">
                    <login-form
                        class="login-form" @persistence="loginPersistent=$event"
                    />
                </q-card>
            </div>
        </div-->

        <q-page class='relative-position' :class="pageClasses">
            <slot name="page" :navs="navs">
            </slot>
        </q-page>

        <fab-manager />

        <q-btn
            v-if="$slots.left"
            class="ld-fab"
            :class="{'opacity-05': ldOpen}"
            direction="right"
            :color="ldOpen ? 'sx-black' : 'sx-dark-green'"
            :icon="'fa fa-sliders-h'"
            @click="ldOpen = !ldOpen"
        >
            <q-tooltip v-if="ldOpen">
                Hide filters
            </q-tooltip>
            <q-tooltip v-else>
                Show filters
            </q-tooltip>
        </q-btn>

       <!--  <q-btn
            v-if="$slots.right"
            class="rd-fab"
            :class="{'opacity-05': rdOpen}"
            direction="right"
            :color="rdOpen ? 'sx-black' : 'sx-dark-green'"
            :icon="'fa fa-sliders-h'"
            @click="rdOpen = !rdOpen"
        >
            <q-tooltip v-if="ldOpen">
                Hide filters
            </q-tooltip>
            <q-tooltip v-else>
                Show filters
            </q-tooltip>
        </q-btn> -->
    </q-page-container>
  </q-layout>
</template>

<style>
    /*
    #at-fab{
        position: fixed;
        right: 1.5rem;
        bottom: 1.5rem;
        opacity: .5;
        z-index: 3001;
        transition: opacity .5s;
    }

    #at-fab:hover{
        opacity: 1;
    }*/

    /*#floating-action-buttons{
        position: fixed;
        bottom: 0px;
        right: 0px;
        padding-bottom: 1.5em;
        padding-right: 1.5em;
    }*/
</style>

<style scoped>
    .ld-fab{
        font-size: 1.5rem;
        position: fixed;
        left: 1.5rem;
        bottom: 1.5rem;
        z-index: 3001;
        transition: opacity .5s;
    }


    .login-form{
        pointer-events: all;
    }
    
    .nav-button .nav-label{
        font-weight: 500;
    }

    .nav-button{
        font-size: 0.8rem;
        border-left: 1px solid white;
    }

    .nav-button .nav-label{
        font-size: 0.8rem !important;
    }
    
    header.dev{
        background-color: #0d47a1;
    }

    .dev .nav-buttons .q-btn.active, .dev #home-button.active{
        background-color: #1976d2 !important;
    }

    #home-button.active{
        background-color: var(--q-dark);
    }
    
    .nav-menu-active{
        color: var(--q-accent);
    }

    #leftDrawerResize{
        right: -4px;
        position: fixed;
        width: 8px;
        height: 100%;
        z-index: 1000;
        cursor: ew-resize;
    }

    #rightDrawerResize{
        left: -4px;
        position: fixed;
        width: 8px;
        height: 100%;
        z-index: 1000;
        cursor: ew-resize;
    }

    .submenu{
        transition-duration: 0.2s;
        transition-property: transform;
    }

    .submenu-opened{
        transform:  rotate(180deg);
    }

    .instance-label{
        font-size: 30px;
        font-weight: bold;
    }

</style>

<script>
import axios from 'axios';
import {ref, inject, computed, provide} from "vue";
import {QBtn, QBtnDropdown, Screen} from "quasar";

import {hoverDropdown} from "@screenx/core/composables/dropdown.js";
import {urls} from "@screenx/core/utils.js";

import LoginForm from '@screenx/core/components/LoginForm.vue';
import '@screenx/core/assets/css/screenx.css';

import logoutNotify from "@screenx/core/composables/logoutNotify.js";
import FabManager from "./components/FabManager.vue";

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
        /*LoginForm,*/ FabManager,
        // QBtn, QBtnDropdown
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

        const nav = ref("home");

        function processNav(nav){
            for(const n of nav){
                if(n.icon.includes("assets")){
                    n.icon_path = require(`${n.icon}`);
                    n.icon = `img:${n.icon_path}`;
                }
                n.style = "";
                if(n.icon.startsWith("fad")){
                    n.style = "--fa-secondary-color: var(--q-accent); --fa-secondary-opacity: 1;";
                }
                if(n.children && n.children.length){
                    n.menu = false;
                    n.events = hoverDropdown(null, (val)=>{
                        for(const nav of navs.value){
                            if(nav.name == n.name){
                                nav.menu = val;
                            }
                        }
                    }, 100);
                    processNav(n.children);
                }
                else{
                    n.events = {};
                }
            }
            return nav;
        }

        const navigation = inject("navigation");
        const navs = ref(processNav(navigation));
        for(const n of navs.value){
            if(n.active){
                nav.value = n.name;
                break
            }
            if(n.children !== undefined && n.children.length > 0){
                for(const c of n.children){
                    if(c.active){
                        nav.value = n.name;
                        break
                    }
                }
            }
        }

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

        provide("leftDrawerOpen", ldOpen);
        provide("rigthDrawerOpen", rdOpen);

        return {
            profileUrl, nav, navs, user: inject("user"), navImport, navBooking, navNotebook, supportUrl: inject("support_url"),
            ldOpen, rdOpen,
        };
    },
    data(){
        // let nav = "home";
        
        //const loginOpened = window.location.search.startsWith("?next=") || (window.USER == null && window.location.pathname == "/");
        
        return {
            ldWidth: this.ldStartWidth,
            rdWidth: this.rdStartWidth,
            //loginOpened,
            instanceLabel: window.INSTANCE_LABEL,
            /*screenxLogo: require("./assets/img/screenx-logo-light-2.svg"),*/
            screenxIcon: require("@screenx/core/assets/img/screenx-icon.svg"),
            loginPersistent: false,
        }
    },
    methods: {
        async logout(){
            await axios.get(await urls("logout"));
            window.location.reload();
        },
        resizeLd(evt){
            let nv = evt.position.left;
            nv = Math.max(Math.min(nv, 800), 200)
            this.ldWidth = nv;
        },
        resizeRd(evt){
            let nv = window.innerWidth - evt.position.left;
            nv = Math.max(Math.min(nv, 800), 200)
            this.rdWidth = nv;
        },
        closeMenu(n){
            for(const nav of this.navs){
                if(nav.name != n.name){
                    nav.menu = false;
                }
            }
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
        /*ldfabStyle(){
            if(this.ldOpen){
                return `left: ${this.ldWidth - 35}px;bottom: 5px;`;
            }
            else{
                return "left: 0px;bottom: 5px;"
            }
        },*/
        
        flatNav(){
            const res = [];
            for(const n of this.navs){
                res.push(n);
                for(const ch of n.children || []){
                    res.push(ch);
                }
            }
            return res;
        }
    },
    mounted(){
        const msgs = window.MESSAGES;
        const typeMap = {
            success: "positive",
            error: "negative",
            warning: "warning",
            info: "info",
        }

        for(const mt of ["error", "warning", "success", "info"]){
            if(msgs[mt] && msgs[mt].length){
                for(const m of msgs[mt]){
                    this.$q.notify({
                        message: m,
                        type: typeMap[mt],
                    });
                }
            }
        }
        window.MESSAGES = {};

    }
}
</script>

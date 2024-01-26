<template>
  <q-layout view="hHh lpR fFf">

    <q-header elevated class="bg-primary text-white">
      <q-toolbar class="justify-between">
        <div class="flex text-weight-bold full-width">
            <q-btn type="a" href="/" flat>
                <img height="32" src="./assets/img/elnx-logo-light.svg" id="elnx-logo"/>
            </q-btn>

            <q-btn-group flat class="nav-buttons grid-gap-025" v-if="$q.screen.gt.sm && user">
                <template
                    :key="n.name" v-for="n in navs"
                >                
                    <q-btn
                        v-if="n.name !== 'new'"
                        class="nav-button q-px-md"
                        flat type="a" :href="n.href"
                        :style="n.style"
                        :class="{'nav-active-menu': n.active?.indexOf(navActive) > -1}"
                        style="font-size: 0.8rem;"
                        :target="n.target ? n.target : ''"
                    >
                        <q-icon class="q-mr-sm fs-11" color="sx-green" :name="n.icon"></q-icon>
                        <span class="nav-label">
                            {{n.label}}
                        </span>
                    </q-btn>

                    <q-btn
                        v-else
                        class="q-px-md"
                        type="a" :href="n.href"
                        color="sx-dark-green"
                        unelevated
                        style="font-size: 0.8rem; border-radius: 2px"
                    >
                        <q-icon class="q-mr-sm fs-15" color="sx-white" :name="n.icon"></q-icon>
                        <span class="nav-label">
                            {{n.label}}
                        </span>

                        <q-tooltip>Add new project notebook</q-tooltip>
                    </q-btn>
                </template>
            </q-btn-group>

            
            <q-btn flat icon="fa fa-bars" v-else-if="user">
                <q-menu class="full-width bg-dark" self="top middle" style="color: white; border-radius: 0px; top: 50px">
                    <q-list class="menu_collapsed">
                        <q-item
                            :key="n.name" v-for="n in navs"
                            clickable tag="a" :href="n.href"
                            style="border-bottom: solid #d2d2d2 1px"
                            :class="{'nav-active-menu': n.active?.indexOf(navActive) > -1}"
                            :style="n.style"
                        >
                            <div class="flex items-center grid-gap-1">
                                <q-icon :name="n.icon" class="fs-12" color="sx-green"></q-icon>
                                <span class="fw-500 text-uppercase">{{n.label}}</span>
                            </div>
                        </q-item>
                    </q-list>
                </q-menu>
            </q-btn>
        </div>

        <div class="flex no-wrap grid-gap-05">
            <template v-if="user">
                <q-btn
                    color="sx-blue"
                    icon="far fa-user-crown" type="a" href="/admin" v-if="user.superuser"
                >   
                    <q-tooltip>Admin</q-tooltip>
                </q-btn>

                <!-- <q-btn v-show='$q.screen.lt.md'
                    flat icon="far fa-book" type="a" href="/notebook"
                >
                    <q-tooltip>Notebook</q-tooltip>
                </q-btn>

                <q-btn v-show='$q.screen.lt.md'
                    flat icon="far fa-calendar-alt" type="a" href="navBooking.href" disable
                >   
                    <q-tooltip>Booking</q-tooltip>
                </q-btn> -->

                <q-btn color="sx-dark-green" type="a" :href="urls.profile || ''">
                    <div class="flex items-center no-wrap grid-gap-05">
                        <i class="far fa-user fs-15"></i>
                        <div class="fs-07 lh-1 text-left" v-show="$q.screen.gt.sm" v-if="user.first_name"> 
                            <div>{{user.first_name}}</div>
                            <div>{{user.last_name}}</div>
                        </div>
                    </div>
                    <q-tooltip>Profile</q-tooltip>
                </q-btn>
                <q-btn color="sx-dark-gray" type="a" :href="urls.logout || ''" icon="fa fa-sign-out">
                    <q-tooltip>Log out</q-tooltip>
                </q-btn>
            </template>
            <q-btn type="a" :href="urls.login || ''" icon="far fa-user" flat v-else>
                <q-tooltip>Login</q-tooltip>
            </q-btn>
        </div>
      </q-toolbar>
    </q-header>

    <q-drawer
      v-model="ldOpen"
      bordered
      class="bg-grey-2 relative-position"
      :width="ldWidth"
      :overlay="$q.screen.lt.lg"
      behavior="desktop"
      style="padding-bottom: 5rem;"
    >
        <div id="leftDrawerResize"
            v-touch-pan.horizontal.prevent.mouse="resizeLd"
        ></div>
        <slot name="left">
        </slot>
    </q-drawer>

    <q-page-container>
        <q-page class='relative-position'>
            <slot name="page"></slot>
        </q-page>

        <q-btn
            v-if="$slots.left"
            id="ld-fab"
            :class="{'opacity-05': ldOpen}"
            direction="right"
            :color="ldOpen ? 'sx-black' : 'sx-dark-green'"
            icon="fa fa-sliders-h"
            @click="ldOpen = !ldOpen"
        >
            <q-tooltip v-if="ldOpen">
                Hide filters
            </q-tooltip>
            <q-tooltip v-else>
                Show filters
            </q-tooltip>
        </q-btn>
    </q-page-container>


    <q-footer elevated class="q-px-sm q-pt-sm q-pb-xs flex items-center justify-center bg-primary text-white fw-500 fs-08 grid-gap-15" :reveal="true">
        <a href="https://img.cas.cz/en" target="_blank">
            <img height="24" style="filter: brightness(0) invert(1);" src="./assets/img/img-logo.png" id=""/>
        </a>
        <a href="https://openscreen.cz" target="_blank">
            <img height="32" v-show="$q.screen.gt.sm" src="./assets/img/CZ-OPENSCREEN-logo-white.svg" id=""/>
            <img height="32" v-show="$q.screen.lt.sm" src="./assets/img/CZ-OPENSCREEN-logo-short-white.svg" id=""/>
        </a>
        <div><i class="far fa-copyright q-mr-xs"></i>{{ startYear}} - {{ currentYear }} ELNX</div>
        <!-- <a href="https://elnx-docs.chembio.cz" class="text-white">
            <i class="far fa-file-alt"></i>
            Docs
        </a> -->

        <q-btn flat dense size="sm" type="link" href="/logout" v-if="user" class="text-sx-white fs-08">
            <i class="fs-09 fas fa-sign-out"></i>
            <span class="q-ml-xs" v-show="$q.screen.gt.sm">Logout</span>
        </q-btn>

        <q-btn flat dense size="sm" type="link" href="/login" class="text-sx-white fs-08" v-else>
            <i class="fs-09 far fa-user"></i>
            <span class="q-ml-xs" v-show="$q.screen.gt.sm">Login</span>
        </q-btn>
    </q-footer>
  </q-layout>
</template>

<style>
    #leftDrawerResize{
        right: -4px;
        position: fixed;
        width: 8px;
        height: 100%;
        z-index: 1000;
        cursor: ew-resize;
    }

    #ld-fab{
        font-size: 1.5rem;
        position: fixed;
        left: 1.5rem;
        bottom: 1.5rem;
        z-index: 3001;
        transition: opacity .5s;
    }
</style>

<script>
    import {ref} from "vue";
    import {Screen} from "quasar";

    import '@screenx/core/assets/css/screenx.css';
    import {urls} from "@screenx/core/utils";

    export default {
        setup(props, {slots}){
            const ldOpen = ref(Boolean(slots.left && Screen.gt.sm));
            const ldWidth = ref(400);
            const navs = ref([
                {'name': 'new', 'href': '/projects/add', 'icon': 'far fa-plus-square', 'label': 'NEW', "active": []},
                {'name': 'notebook', 'href': '/notebook', 'icon': 'far fa-book', 'label': 'NOTEBOOKS', "active": ["notebook", "projects"]},
                {'name': 'booking', 'href': '/booking/absence', 'icon': 'far fa-calendar-alt', 'label': 'booking', "active": ["booking"]},
                {'name': 'docs', 'href': 'https://elnx-docs.chembio.cz', 'icon': 'far fa-file-alt', 'label': 'documentation', "active": [], target: "_blank"},
                {'name': 'support', 'href': '***REMOVED***', 'icon': 'far fa-headset', 'label': 'support', "active": [], target: "_blank"},
            ]);
            
            function resizeLd(evt){
                let nv = evt.position.left;
                nv = Math.max(Math.min(nv, 600), 200)
                ldWidth.value = nv;
            }
            const startYear = window.START_YEAR;
            const currentYear = window.CURRENT_YEAR;
            const navActive = ref(window.ACTIVE_NAV);
            const user = ref(window.USER);
            const _urls = ref({});
            urls(["login", "logout", "profile"]).then(([li, lo, p])=>{
                _urls.value = {
                    login: li,
                    logout: lo,
                    profile: p,
                }
            })
            return {
                user, urls: _urls, ldOpen, ldWidth, resizeLd, navs, navActive, currentYear, startYear
            }
        }
    }
</script>
<template>
  <q-layout view="hHh lpR fFf">

    <q-header elevated class="bg-primary text-white">
      <q-toolbar class="justify-between">
        <div class="flex text-weight-bold">
            <q-toolbar-title>
              <q-btn type="a" href="/" flat>
                <img height="32" src="./assets/img/elnx-logo-light.svg" id="elnx-logo"/>
              </q-btn>
            </q-toolbar-title>

            <q-btn-group flat class="nav-buttons" v-if="$q.screen.gt.md && user">
                <template
                    :key="n.name" v-for="n in navs"
                >                
                        <!-- v-bind="n.events" -->
                        <!-- @mouseenter="closeMenu(n)" -->
                        <!-- :class="{'active': nav==n.name}" -->
                    <q-btn
                        class="nav-button q-px-md"
                        flat type="a" :href="n.href"
                        :style="n.style"
                        style="font-size: 0.8rem;"
                    >
                        <q-icon class="q-mr-sm fs-11" color="sx-green" :name="n.icon"></q-icon>
                        <span class="nav-label">
                            {{n.label}}
                        </span>
                        <!-- <div v-if="nav==n.name" class="absolute-bottom active-indicator"></div> -->
                    </q-btn>
                </template>
            </q-btn-group>
        </div>

        <div>
            <template v-if="user">
                <q-btn
                    flat icon="far fa-user-crown" type="a" href="/admin" v-if="user.superuser"
                >   
                    <q-tooltip>Admin</q-tooltip>
                </q-btn>
               <!--  <q-btn
                    flat icon="far fa-book" type="a" href="navNotebook.href"
                    :class="{'nav-menu-active': navNotebook.active}"
                >   
                    <q-tooltip>Notebook</q-tooltip>
                </q-btn>

                <q-btn
                    flat icon="far fa-calendar-alt" type="a" href="navBooking.href"
                    class="{'nav-menu-active': navBooking.active}"
                >   
                    <q-tooltip>Booking</q-tooltip>
                </q-btn> -->

                <q-btn type="a" :href="urls.profile || ''" icon="fa fa-user" flat>
                    <q-tooltip>Edit profile</q-tooltip>
                </q-btn>
                <q-btn type="a" :href="urls.logout || ''" icon="fa fa-sign-out" flat>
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
            class="ld-fab"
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
            <img height="32" src="./assets/img/CZ-OPENSCREEN-logo-white.svg" id=""/>
        </a>
        <div><i class="far fa-copyright q-mr-xs"></i>2023 ELNX</div>
        <a href="https://elnx-docs.chembio.cz" class="text-white">
            <i class="far fa-file-alt"></i>
            Docs
        </a>

        <a href="/logout" v-if="user" class="text-sx-white">
            <i class="far fa-sign-out"></i>
            Logout
        </a>
        <a href="/login" class="text-sx-white" v-else>
            <i class="far fa-user"></i>
            Login
        </a>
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

    .ld-fab{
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
                {'name': 'notebook', 'href': '/notebook', 'icon': 'far fa-book', 'label': 'NOTEBOOKS'},
                {'name': 'booking', 'href': '/booking', 'icon': 'far fa-calendar-alt', 'label': 'booking'},
                {'name': 'docs', 'href': 'https://elnx-docs.chembio.cz', 'icon': 'far fa-file-alt', 'label': 'documentation'},
            ]);
            
            function resizeLd(evt){
                let nv = evt.position.left;
                nv = Math.max(Math.min(nv, 600), 200)
                ldWidth.value = nv;
            }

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
                user, urls: _urls, ldOpen, ldWidth, resizeLd, navs
            }
        }
    }
</script>
<template>
  <q-layout view="hHh lpR fFf">

    <q-header elevated class="bg-primary text-white">
      <q-toolbar>
        <q-toolbar-title>
          <!-- <q-avatar>
            <img src="https://cdn.quasar.dev/logo-v2/svg/logo-mono-white.svg">
          </q-avatar> -->
          <q-btn type="a" href="/" flat>
            ELNX
          </q-btn>
        </q-toolbar-title>
        <div>
            <template v-if="user">
                <q-btn type="a" :href="urls.profile || ''" icon="fa fa-user" flat>
                    <q-tooltip>Edit profile</q-tooltip>
                </q-btn>
                <q-btn type="a" :href="urls.logout || ''" icon="fa fa-sign-out" flat>
                    <q-tooltip>Log out</q-tooltip>
                </q-btn>
            </template>
            <q-btn type="a" :href="urls.login || ''" icon="fa fa-sign-in" flat v-else>
                <q-tooltip>Log in</q-tooltip>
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
                user, urls: _urls, ldOpen, ldWidth, resizeLd
            }
        }
    }
</script>
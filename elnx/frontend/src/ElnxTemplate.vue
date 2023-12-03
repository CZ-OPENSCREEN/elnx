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

    <q-page-container>
        <q-page class='relative-position'>
            <slot name="page"></slot>
        </q-page>
    </q-page-container>

  </q-layout>
</template>

<script>
    import {ref} from "vue";

    import '@screenx/core/assets/css/screenx.css';
    import {urls} from "@screenx/core/utils";

    export default {
        setup(){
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
                user, urls: _urls
            }
        }
    }
</script>
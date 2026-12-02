<template>
  <q-layout view="hHh lpR fFf">

    <q-header elevated class="bg-primary text-white" v-if="!embedded">
      <q-toolbar class="justify-between">
        <div class="flex text-weight-bold full-width">
            <q-btn type="a" href="/" flat>
                <img height="32" src="./assets/img/elnx-logo-light.svg" id="elnx-logo"/>
            </q-btn>

            <nav-menu v-if="user" :navs="navs" :desktop-mode="$q.screen.gt.sm"></nav-menu>
        </div>

        <div class="flex no-wrap grid-gap-05">
            <span v-if="instanceLabel" class="text-white instance-label q-pa-none">{{instanceLabel}}</span>
            <template v-if="user">
                <q-btn
                    color="sx-blue"
                    class="q-px-sm"
                    icon="sym_o_crown" type="a" href="/admin" v-if="user.superuser || user.staff"
                >
                    <q-tooltip>Admin</q-tooltip>
                </q-btn>

                <q-btn color="sx-dark-green" type="a" :href="urls.profile || ''" class="q-py-none q-px-sm"
                       data-testid="account-info" :data-username="user.username">
                    <div class="flex items-center no-wrap">
                        <q-icon name="sym_o_person" class="fs-15" />
                        <div class="fs-15 fw-400 lh-1 text-left flex no-wrap" v-show="$q.screen.gt.sm">
                            <span v-if="user.first_name" style="border-right: solid white 2px;" class="q-ml-sm q-pr-sm">
                                {{ user.first_name[0] }}<template v-if="user.last_name">{{ user.last_name[0] }}</template>
                            </span>

                            <div class="flex no-wrap grid-gap-025 q-ml-sm" v-if="user.groups.length > 0">
                                <q-badge color="white" text-color="sx-dark-green" rounded class="fw-600" v-for="ug in user.groups" :key="ug.id">
                                    <span v-if="ug.short_name">{{ ug.short_name }}</span>
                                    <span class="ellipsis" style="max-width: 2rem" v-else>{{ ug.name }}</span>
                                </q-badge>
                            </div>
                        </div>
                    </div>
                    <q-tooltip>
                        {{user.first_name}} {{user.last_name}} <i>({{user.username}})</i>
                        <div v-for="ug in user.groups">
                            {{ ug.name }} <b v-if="ug.head">HEAD</b>
                        </div>
                    </q-tooltip>
                </q-btn>
                <q-btn color="sx-dark-gray" icon="sym_o_logout" @click="screenxLogout()">
                    <q-tooltip>Log out</q-tooltip>
                </q-btn>
            </template>
            <q-btn type="a" :href="urls.login || ''" icon="sym_o_person" flat v-else>
                <q-tooltip>Login</q-tooltip>
            </q-btn>
        </div>
      </q-toolbar>
    </q-header>

    <resizable-drawer v-model="ldOpen"
                      :start-width="400"
                      :overlay="noLdFab ? false : $q.screen.lt.lg"
                      :fab="!!$slots.left && !noLdFab" >
        <slot name="left" />
    </resizable-drawer>

    <q-page-container>
        <q-page class='relative-position'>
            <slot name="page"></slot>
        </q-page>

        <fab-manager />
    </q-page-container>


    <q-footer
        v-if="!embedded" elevated :reveal="true"
        class="q-px-sm q-pt-sm q-pb-xs flex items-center justify-center bg-primary text-white fw-500 fs-08 grid-gap-15"
    >
        <a href="https://img.cas.cz/en" target="_blank">
            <img height="24" style="filter: brightness(0) invert(1);" src="./assets/img/img-logo.png" id=""/>
        </a>
        <a href="https://openscreen.cz" target="_blank">
            <img height="32" src="./assets/img/CZ-OPENSCREEN-logo-white.svg" id=""/>
        </a>
        <div><q-icon name="sym_o_copyright" class="q-mr-xs" />{{ startYear}} - {{ currentYear }} ELNX</div>

        <q-btn flat dense size="sm" @click="screenxLogout()" v-if="user" class="text-sx-white fs-08" v-show="$q.screen.gt.sm">
            <q-icon name="sym_o_logout" class="fs-09" />
            <span class="q-ml-xs">Logout</span>
        </q-btn>

        <q-btn flat dense size="sm" type="link" href="/login" class="text-sx-white fs-08" v-else v-show="$q.screen.gt.sm">
            <q-icon name="sym_o_person" class="fs-09" />
            <span class="q-ml-xs">Login</span>
        </q-btn>
        <div v-if="version" class="version-footer">
            <div class="version-row">
                <div>Version:</div>
                <div>{{version || " - "}}</div>
            </div>
        </div>
    </q-footer>
  </q-layout>
</template>

<style scoped>
    .instance-label{
        font-size: 30px;
        font-weight: bold;
    }
    .version-footer{
        font-size: .6em;
        }


    .version-footer .version-row{
        display: grid;
        grid-template-columns: 80px auto;
    }
</style>

<script>
    import {ref, inject} from "vue";
    import {Screen} from "quasar";

    import FabManager from "@screenx/core/components/FabManager.vue";
    import ResizableDrawer from "@screenx/core/components/ResizableDrawer.vue";
    import NavMenu from "@screenx/core/components/NavMenu.vue";
    import '@screenx/core/assets/css/screenx.css';
    import {urls} from "@screenx/core/utils";
    import {useNavigation} from "@screenx/core/composables/navigation.js";
    import {useWindowMessages} from "@screenx/core/composables/windowMessages.js";
    import {screenxLogout} from "@screenx/core/composables/logout.js";

    export default {
        components: {FabManager, ResizableDrawer, NavMenu},
        props: {
            embedded: {
                type: Boolean,
                default: false,
            },
            noLdFab: {
                type: Boolean,
                default: false,
            },
            instanceLabel: String
        },
        setup(props, {slots}){
            const {navs} = useNavigation(inject("navigation"));

            const ldOpen = ref(Boolean(slots.left && !Screen.lt.lg));

            const startYear = window.START_YEAR;
            const currentYear = window.CURRENT_YEAR;
            const user = inject("user");
            const version = inject("version");
            const _urls = ref({});
            urls(["login", "profile"]).then(([li, p])=>{
                _urls.value = {
                    login: li,
                    profile: p,
                }
            });

            useWindowMessages();

            return {
                user, urls: _urls, screenxLogout, ldOpen, navs, currentYear, startYear, version,
                instanceLabel: window.INSTANCE_LABEL,
            }
        }
    }
</script>

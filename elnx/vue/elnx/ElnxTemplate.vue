<template>
  <q-layout view="hHh lpR fFf">

    <q-header elevated class="bg-primary text-white" v-if="!embedded">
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
                        v-if="n.name !== 'projects_add'"
                        class="nav-button q-px-md"
                        flat type="a" :href="n.href"
                        :style="n.style"
                        :class="{'nav-active-menu': n.active}"
                        style="font-size: 0.8rem;"
                        :target="n.target_blank ? '_blank' : ''"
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


            <q-btn flat icon="sym_o_menu" v-else-if="user">
                <q-menu class="full-width bg-dark" self="top middle" style="color: white; border-radius: 0px; top: 50px">
                    <q-list class="menu_collapsed">
                        <q-item
                            :key="n.name" v-for="n in navs"
                            clickable tag="a" :href="n.href"
                            style="border-bottom: solid #d2d2d2 1px"
                            :class="{'nav-active-menu': n.active}"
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
            <span v-if="instanceLabel" class="text-white instance-label q-pa-none">{{instanceLabel}}</span>
            <template v-if="user">
                <q-btn
                    color="sx-blue"
                    class="q-px-sm"
                    icon="sym_o_crown" type="a" href="/admin" v-if="user.superuser || user.staff"
                >
                    <q-tooltip>Admin</q-tooltip>
                </q-btn>

                <q-btn color="sx-dark-green" type="a" :href="urls.profile || ''" class="q-py-none q-px-sm">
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
                        {{user.first_name}} {{user.last_name}}
                        <div v-for="ug in user.groups">
                            {{ ug.name }} <b v-if="ug.head">HEAD</b>
                        </div>
                    </q-tooltip>
                </q-btn>
                <q-btn color="sx-dark-gray" type="a" :href="urls.logout || ''" icon="sym_o_logout">
                    <q-tooltip>Log out</q-tooltip>
                </q-btn>
            </template>
            <q-btn type="a" :href="urls.login || ''" icon="sym_o_person" flat v-else>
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
      :overlay="noLdFab ? false : $q.screen.lt.lg"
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
            v-if="$slots.left && !noLdFab"
            id="ld-fab"
            :class="{'opacity-05': ldOpen}"
            direction="right"
            :color="ldOpen ? 'sx-black' : 'sx-dark-green'"
            icon="sym_o_tune"
            @click="ldOpen = !ldOpen"
        >
            <q-tooltip v-if="ldOpen">
                Hide filters
            </q-tooltip>
            <q-tooltip v-else>
                Show filters
            </q-tooltip>
        </q-btn>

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

        <q-btn flat dense size="sm" type="link" href="/logout" v-if="user" class="text-sx-white fs-08" v-show="$q.screen.gt.sm">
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


    #at-fab{
        position: fixed;
        right: 1.5rem;
        bottom: 1.5rem;
        z-index: 3001;
        transition: opacity .5s;
        opacity: .5;
    }

    #at-fab:hover {
        opacity: 1;
    }
</style>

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
    import {ref, inject, onMounted} from "vue";
    import {Screen, Notify} from "quasar";

    // import asyncTasks from "@screenx/core/components/asyncTasks";
    import FabManager from "@screenx/core/components/FabManager.vue";
    import '@screenx/core/assets/css/screenx.css';
    import {urls, processGlobImport} from "@screenx/core/utils";
    import {hoverDropdown} from "@screenx/core/composables/dropdown.js";
    const icons = processGlobImport(
        /packages\/(\w+)\/assets\/img\/icons\/([a-zA-Z0-9_-]+)\.svg/,
        import.meta.glob(
            "/packages/*/assets/img/icons/*.svg",
            {eager: true, query: "?no-inline", import: "default"}
        ),
    );

    export default {
        components: {FabManager},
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
            const ldOpen = ref(Boolean(slots.left && Screen.gt.sm));
            const ldWidth = ref(400);
        const nav = ref("home");

        function processNav(navigation){
            // let active = false;
            for(const n of navigation){
                if(n.active){
                    nav.value = n.name;
                    // active = true;
                }
                for(const c of n.children || []){
                    if(c.active){
                        nav.value = n.name;
                        // break
                    }
                }
                if(Array.isArray(n.icon)){
                    const [imodule, iname] = n.icon;
                    if (icons[imodule][iname] == null){
                        throw new Error(`Icon ${imodule}.${iname} doesn't exist`)
                    }
                    n.icon = `img:${icons[imodule][iname]}`;
                }
                n.style = "";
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
            return navigation;
        }

        const navigation = inject("navigation");
        const navs = ref(processNav(navigation));


            let relm;
            function resizeLd(evt){
                const tp = evt.evt.target.parentElement;
                if(tp){
                    relm = tp.getBoundingClientRect();
                }
                if(relm){
                    let nv = evt.position.left - relm.left;
                    nv = Math.max(Math.min(nv, 600), 200)
                    ldWidth.value = nv;

                }
            }
            const startYear = window.START_YEAR;
            const currentYear = window.CURRENT_YEAR;
            const user = inject("user");
            const version = inject("version");
            const _urls = ref({});
            urls(["login", "logout", "profile"]).then(([li, lo, p])=>{
                _urls.value = {
                    login: li,
                    logout: lo,
                    profile: p,
                }
            });

            onMounted(function(){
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
                            Notify.create({
                                message: m,
                                type: typeMap[mt],
                            });
                        }
                    }
                }
                window.MESSAGES = {};

            });

            return {
                user, urls: _urls, ldOpen, ldWidth, resizeLd, navs, currentYear, startYear, version,
                instanceLabel: window.INSTANCE_LABEL,
            }
        }
    }
</script>

<template>
    <q-btn-group v-if="desktopMode" flat class="nav-buttons">
        <template v-for="n in navs.filter(n => !n.omit)" :key="n.name">
            <q-btn v-if="n.primary"
                   class="q-px-md"
                   type="a" :href="n.href"
                   :target="n.target_blank ? '_blank' : ''"
                   color="sx-dark-green"
                   unelevated
                   style="font-size: 0.8rem; border-radius: 2px;" >
                <q-icon class="q-mr-sm fs-15" color="sx-white" :name="n.icon"></q-icon>
                <span class="nav-label">
                    {{n.label}}
                </span>
                <q-tooltip v-if="n.tooltip">{{n.tooltip}}</q-tooltip>
            </q-btn>

            <q-btn-dropdown v-else-if="n.children?.length && n.childrenSplit"
                            class="nav-button" split flat
                            :class="{'active': isActive(n)}"
                            type="a" :href="n.href"
                            :style="n.style"
                            style="font-size: 0.8rem;" >
                <template #label>
                    <q-icon class="q-mr-sm" :name="n.icon"></q-icon>
                    <span class="nav-label">
                        {{n.label}}
                    </span>
                    <q-tooltip v-if="n.tooltip">{{n.tooltip}}</q-tooltip>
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

            <q-btn v-else
                   class="nav-button q-px-md" flat
                   :class="{'active': isActive(n)}"
                   type="a" :href="n.href"
                   :target="n.target_blank ? '_blank' : ''"
                   :style="n.style"
                   style="font-size: 0.8rem;"
                   v-bind="n.events"
                   @mouseenter="closeMenu(n)" >
                <q-icon class="q-mr-sm" :name="n.icon"></q-icon>
                <span class="nav-label">
                    {{n.label}}
                </span>
                <q-tooltip v-if="n.tooltip">{{n.tooltip}}</q-tooltip>
                <q-icon class="submenu" right
                        :class="{'submenu-opened': n.menu}"
                        v-if="n.children?.length"
                        name="sym_o_arrow_drop_down" />
                <q-menu no-parent-event v-model="n.menu" v-if="n.children" v-bind="n.events"
                        :transition-duration="200" >
                    <q-list>
                        <q-item tag="a" :href="ch.href" v-for="ch in n.children" :key="ch.href" class="bg-dark text-white">
                            <q-item-section avatar>
                                <q-icon :style="ch.style" :name="ch.icon"></q-icon>
                            </q-item-section>
                            <q-item-section>
                                {{ch.label}}
                            </q-item-section>
                            <q-tooltip v-if="ch.tooltip">{{ch.tooltip}}</q-tooltip>
                        </q-item>
                    </q-list>
                </q-menu>
            </q-btn>
        </template>
    </q-btn-group>

    <q-btn v-else flat icon="sym_o_menu">
        <q-menu class="full-width bg-dark" self="top middle" style="color: white; border-radius: 0px;">
            <q-list class="menu_collapsed">
                <q-item v-for="n in flatNav" :key="n.name"
                        clickable tag="a" :href="n.href"
                        :target="n.target_blank ? '_blank' : ''"
                        style="border-bottom: solid #d2d2d2 1px;"
                        :style="n.style"
                        class="text-uppercase fs-08 fw-500"
                        :class="{'nav-active-menu': isActive(n)}" >
                    <q-item-section avatar>
                        <q-icon :name="n.icon"></q-icon>
                    </q-item-section>
                    <q-item-section>{{n.label}}</q-item-section>
                    <q-tooltip v-if="n.tooltip">{{n.tooltip}}</q-tooltip>
                </q-item>
            </q-list>
        </q-menu>
    </q-btn>
</template>

<style scoped>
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

    .dev .nav-buttons .q-btn.active{
        background-color: #1976d2 !important;
    }

    .submenu{
        transition-duration: 0.2s;
        transition-property: transform;
    }

    .submenu-opened{
        transform:  rotate(180deg);
    }
</style>

<script setup>
    import {computed} from "vue";
    import {useQuasar} from "quasar";

    const props = defineProps({
        navs: { type: Array, required: true },
        // desktop button group is shown instead of the collapsed menu
        desktopMode: { type: Boolean, required: true },
    });

    // navigation items flattened one level deep, for the collapsed menu
    const flatNav = computed(() => props.navs.flatMap(n => [n, ...(n.children ?? [])]))

    function isActive(n){
        return n.active || (n.children ?? []).some(ch => ch.active);
    }

    function closeMenu(n){
        for(const item of props.navs){
            if(item.name != n.name){
                item.menu = false;
            }
        }
    }
</script>
